#!/usr/bin/env python3
"""Configurations: one way of asking one model, stored as v3/configs/<id>.json.

    python3 -m v3.rounds.configs check                 validate every file
    python3 -m v3.rounds.configs show --config ID      print the resolved configuration
    python3 -m v3.rounds.configs gen-args --config ID  generate.py arguments, one per line
    python3 -m v3.rounds.configs starter [--write]     the starter library (11 fresh, repair for 8B and up)

A configuration file:

    {"schema": "v3-config-1", "id": "qwen35-9b-repair", "model": "qwen35-9b",
     "protocol": "v3-repair-1", "kind": "repair", "samples": 2,
     "sampler": "model", "reasoning": "model", "n_predict": "model",
     "runner": "arm64", "note": "..."}

"model" means "use the registry value". sampler may instead be an object
with some of temperature, top_p, top_k, min_p (laid over the registry
sampler). reasoning may be a registry reasoning object. kind fresh uses a
fresh protocol; kind repair uses v3-repair-1 and only runs on tasks whose
earlier attempts in the same run failed to compile.
"""
import argparse
import copy
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.gen import prompts as P  # noqa: E402
from v3.gen import registry as R  # noqa: E402
from v3.gen.plan import RUNNERS  # noqa: E402
from v3.schema.candidate import is_id  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / "v3" / "configs"
SCHEMA = "v3-config-1"
KINDS = ("fresh", "repair")
FRESH_PROTOCOLS = (P.WHOLE_FN, P.BODY_ONLY)
REPAIR_PROTOCOLS = (P.REPAIR,)
MAX_SAMPLES = 16
KEYS = ("schema", "id", "model", "protocol", "kind", "samples", "sampler", "reasoning", "n_predict", "runner", "note")
# Repair with compiler errors only pays for models of about 8B and up.
REPAIR_MIN_PARAMS_B = 8.0


class ConfigError(ValueError):
    """A configuration file is malformed or refers to something unknown."""


def _need(cond, msg):
    if not cond:
        raise ConfigError(msg)


def validate(obj, reg=None):
    """Return a clean copy of a configuration, or raise ConfigError."""
    reg = reg or R.load()
    _need(isinstance(obj, dict), "configuration is not an object")
    extra = sorted(set(obj) - set(KEYS))
    _need(not extra, f"unknown keys: {', '.join(extra)}")
    _need(obj.get("schema") == SCHEMA, f"schema must be {SCHEMA}")
    cid = obj.get("id")
    _need(is_id(cid), f"bad id {cid!r}")
    where = cid
    model = obj.get("model")
    _need(isinstance(model, str) and model in reg["models"], f"{where}: model {model!r} is not in v3/models.json")
    kind = obj.get("kind")
    _need(kind in KINDS, f"{where}: kind must be fresh or repair")
    protocol = obj.get("protocol")
    allowed = FRESH_PROTOCOLS if kind == "fresh" else REPAIR_PROTOCOLS
    _need(protocol in allowed, f"{where}: protocol {protocol!r} does not fit kind {kind}")
    k = obj.get("samples")
    _need(isinstance(k, int) and not isinstance(k, bool) and 1 <= k <= MAX_SAMPLES,
          f"{where}: samples must be 1..{MAX_SAMPLES}")
    _need(obj.get("runner") in RUNNERS, f"{where}: runner must be one of {', '.join(RUNNERS)}")
    n = obj.get("n_predict")
    _need(n == "model" or (isinstance(n, int) and not isinstance(n, bool) and 64 <= n <= 8192),
          f"{where}: n_predict must be model or 64..8192")
    settings = copy.deepcopy(reg["models"][model]["settings"])
    sampler = obj.get("sampler")
    if sampler != "model":
        _need(isinstance(sampler, dict) and sampler and set(sampler) <= set(R.SAMPLER_KEYS),
              f"{where}: sampler must be model or an object with {', '.join(R.SAMPLER_KEYS)}")
        settings["sampler"] = dict(settings["sampler"], **sampler)
    reasoning = obj.get("reasoning")
    if reasoning != "model":
        _need(isinstance(reasoning, dict), f"{where}: reasoning must be model or an object")
        settings["reasoning"] = dict(reasoning)
    if n != "model":
        settings["n_predict"] = n
    try:
        R.check_settings(settings, where)
    except R.RegistryError as exc:
        raise ConfigError(str(exc)) from None
    _need(isinstance(obj.get("note", ""), str), f"{where}: note must be text")
    clean = {key: copy.deepcopy(obj[key]) for key in KEYS if key in obj}
    clean.setdefault("note", "")
    return clean


def load(cid, config_dir=CONFIG_DIR, reg=None):
    _need(is_id(cid), f"bad configuration id {cid!r}")
    path = Path(config_dir) / f"{cid}.json"
    _need(path.is_file(), f"no configuration file {path.name}")
    obj = validate(json.loads(path.read_text(encoding="utf-8")), reg)
    _need(obj["id"] == cid, f"{path.name}: id {obj['id']!r} does not match the file name")
    return obj


def load_all(config_dir=CONFIG_DIR, reg=None):
    reg = reg or R.load()
    out = {}
    for path in sorted(Path(config_dir).glob("*.json")):
        out[path.stem] = load(path.stem, config_dir, reg)
    return out


def resolved(cfg, reg=None):
    """The configuration with registry values filled in (what a run actually uses)."""
    reg = reg or R.load()
    settings = reg["models"][cfg["model"]]["settings"]
    sampler = dict(settings["sampler"], **(cfg["sampler"] if isinstance(cfg["sampler"], dict) else {}))
    reasoning = cfg["reasoning"] if isinstance(cfg["reasoning"], dict) else settings["reasoning"]
    n_predict = cfg["n_predict"] if cfg["n_predict"] != "model" else settings["n_predict"]
    return dict(cfg, sampler_resolved=sampler, reasoning_resolved=reasoning, n_predict_resolved=n_predict,
                runner_label=RUNNERS[cfg["runner"]], sampler_label=R.sampler_label(sampler))


def gen_args(cfg):
    """generate.py arguments for a configuration (no --model, --tasks, --out)."""
    args = ["--protocol", cfg["protocol"], "--samples", str(cfg["samples"]), "--config-id", cfg["id"]]
    if cfg["n_predict"] != "model":
        args += ["--n-predict", str(cfg["n_predict"])]
    if isinstance(cfg["sampler"], dict):
        args += ["--sampler-json", json.dumps(cfg["sampler"], sort_keys=True, separators=(",", ":"))]
    if isinstance(cfg["reasoning"], dict):
        args += ["--reasoning-json", json.dumps(cfg["reasoning"], sort_keys=True, separators=(",", ":"))]
    return args


def repair_eligible_model(row):
    size = row.get("params_total_b")
    return isinstance(size, (int, float)) and size >= REPAIR_MIN_PARAMS_B


def starter(reg=None):
    """The starter library: one fresh K=4 per model, one repair K=2 per model of 8B and up."""
    reg = reg or R.load()
    out = {}
    for mid, row in sorted(reg["models"].items()):
        out[f"{mid}-fresh"] = {
            "schema": SCHEMA, "id": f"{mid}-fresh", "model": mid, "protocol": P.WHOLE_FN, "kind": "fresh",
            "samples": 4, "sampler": "model", "reasoning": "model", "n_predict": "model", "runner": "arm64",
            "note": "Starter: whole function, 4 samples (sample 0 at temperature 0), registry settings."}
        if repair_eligible_model(row):
            out[f"{mid}-repair"] = {
                "schema": SCHEMA, "id": f"{mid}-repair", "model": mid, "protocol": P.REPAIR, "kind": "repair",
                "samples": 2, "sampler": "model", "reasoning": "model", "n_predict": "model", "runner": "arm64",
                "note": "Starter: repair with compiler errors, 2 samples. Only for models of 8B and up "
                        "(total parameters), where repair is measured to pay."}
    return out


def dump(cfg):
    return json.dumps(cfg, indent=1, ensure_ascii=False) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dir", type=Path, default=CONFIG_DIR)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    s = sub.add_parser("show")
    s.add_argument("--config", required=True)
    g = sub.add_parser("gen-args")
    g.add_argument("--config", required=True)
    st = sub.add_parser("starter")
    st.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "check":
            found = load_all(args.dir)
            print(json.dumps({"configurations": len(found), "ids": sorted(found)}, indent=1))
        elif args.cmd == "show":
            print(json.dumps(resolved(load(args.config, args.dir)), indent=1, sort_keys=True))
        elif args.cmd == "gen-args":
            for a in gen_args(load(args.config, args.dir)):
                if "\n" in a:
                    raise ConfigError("argument with a newline")
                print(a)
        else:
            lib = starter()
            if args.write:
                args.dir.mkdir(parents=True, exist_ok=True)
                for cid, cfg in lib.items():
                    (args.dir / f"{cid}.json").write_text(dump(cfg), encoding="utf-8")
            print(json.dumps(sorted(lib), indent=1))
    except (ConfigError, OSError, ValueError) as exc:
        print(f"configuration error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
