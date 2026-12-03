"""The v3 model registry (v3/models.json) and the settings the generator applies.

A model's settings are the registry defaults with its own settings laid over
them (nested objects are merged one level deep). Ids that are only in the
frozen models.json or pool.json get the defaults.
"""
import copy
import json
from pathlib import Path

from v3.schema.candidate import is_id

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "v3" / "models.json"
OLD_FILES = ("models.json", "pool.json")

REASONING_MODES = ("template_kwarg", "server_flag", "effort", "system_line", "none")
PROMPT_PATHS = ("prefill", "plain", "chat", "raw")
SAMPLER_KEYS = ("temperature", "top_p", "top_k", "min_p")


class RegistryError(ValueError):
    """The registry or a model's settings are malformed."""


def _need(cond, msg):
    if not cond:
        raise RegistryError(msg)


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def merge(base, over):
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = dict(out[k], **v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def check_settings(s, where):
    r = s.get("reasoning")
    _need(isinstance(r, dict) and r.get("mode") in REASONING_MODES, f"{where}: bad reasoning mode")
    if r["mode"] in ("effort", "system_line"):
        _need(isinstance(r.get("value"), str) and r["value"], f"{where}: reasoning mode {r['mode']} needs a value")
    _need(s.get("reasoning_budget") is None or (isinstance(s["reasoning_budget"], int)
                                                 and s["reasoning_budget"] >= -1), f"{where}: bad reasoning_budget")
    sm = s.get("sampler")
    _need(isinstance(sm, dict) and set(sm) == set(SAMPLER_KEYS) and all(_num(sm[k]) for k in SAMPLER_KEYS),
          f"{where}: sampler needs exactly {', '.join(SAMPLER_KEYS)}")
    _need(sm["temperature"] > 0, f"{where}: sampler temperature is for samples 1 and up and must be > 0")
    _need(isinstance(s.get("extra_stop"), list) and all(isinstance(x, str) and x for x in s["extra_stop"]),
          f"{where}: bad extra_stop")
    _need(s.get("slots") in (1, 2, 4), f"{where}: slots must be 1, 2 or 4")
    _need(isinstance(s.get("slot_ctx"), int) and 1024 <= s["slot_ctx"] <= 32768, f"{where}: bad slot_ctx")
    _need(isinstance(s.get("n_predict"), int) and 64 <= s["n_predict"] <= 8192, f"{where}: bad n_predict")
    _need(s["n_predict"] < s["slot_ctx"], f"{where}: n_predict must leave room for the prompt in slot_ctx")
    _need(isinstance(s.get("jinja"), bool), f"{where}: jinja must be true or false")
    _need(s.get("prompt_path") in PROMPT_PATHS, f"{where}: bad prompt_path")
    mem = s.get("memory")
    _need(isinstance(mem, dict) and _num(mem.get("overhead_gib")) and _num(mem.get("gib_per_2k_per_slot")),
          f"{where}: bad memory")
    _need(isinstance(s.get("note"), str), f"{where}: note must be text")
    return s


def load(path=REGISTRY):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    _need(data.get("schema") == "v3-models-1", "registry: wrong schema")
    defaults = data.get("defaults")
    _need(isinstance(defaults, dict), "registry: defaults missing")
    check_settings(defaults, "defaults")
    models = {}
    for row in data.get("models") or []:
        mid = row.get("id")
        _need(is_id(mid), f"registry: bad id {mid!r}")
        _need(mid not in models, f"registry: duplicate id {mid}")
        for key in ("repo", "file", "family", "license"):
            _need(isinstance(row.get(key), str) and row[key], f"{mid}: {key} missing")
        _need(isinstance(row.get("size_bytes"), int) and row["size_bytes"] > 0, f"{mid}: size_bytes missing")
        for key in ("params_total_b", "params_active_b"):
            _need(row.get(key) is None or _num(row[key]), f"{mid}: bad {key}")
        spa = row.get("seconds_per_attempt")
        _need(spa is None or (_num(spa) and spa > 0), f"{mid}: bad seconds_per_attempt")
        settings = check_settings(merge(defaults, row.get("settings")), mid)
        models[mid] = dict(row, settings=settings)
    return {"defaults": defaults, "models": models}


def seconds_per_attempt(reg=None):
    """{model id: measured runner-seconds per attempt} for models that have the hint.

    The hint sizes generation shards (v3/gen/shards.py). It is a measurement,
    not a setting: it never changes what the generator sends.
    """
    reg = reg or load()
    return {mid: row["seconds_per_attempt"] for mid, row in reg["models"].items()
            if row.get("seconds_per_attempt") is not None}


def old_ids(root=ROOT):
    ids = []
    for name in OLD_FILES:
        p = Path(root) / name
        if p.is_file():
            ids += [r["id"] for r in json.loads(p.read_text()) if isinstance(r, dict) and "id" in r]
    return ids


def known(mid, reg=None, root=ROOT):
    reg = reg or load()
    return mid in reg["models"] or mid in old_ids(root)


def settings_for(mid, reg=None):
    """(settings, source). source is "registry" or "defaults"."""
    reg = reg or load()
    if mid in reg["models"]:
        return copy.deepcopy(reg["models"][mid]["settings"]), "registry"
    return copy.deepcopy(reg["defaults"]), "defaults"


def sampler_label(sampler):
    return "t{temperature:g} p{top_p:g} k{top_k:g} m{min_p:g}".format(**sampler)
