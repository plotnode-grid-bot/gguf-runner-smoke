#!/usr/bin/env python3
"""Plan a v3 run: check the workflow inputs and pick the hidden seed.

    python3 -m v3.gen.plan check --models a,b --tasks all|x,y --samples K \
        --protocol P --n-predict N [--shards auto|1..8] [--github-output FILE]
    python3 -m v3.gen.plan expected --models a,b --tasks x,y --samples K --out FILE

`check` writes models (JSON list), tasks (comma list), samples, protocol,
n_predict ("model" or a number), runner_label, matrix and seed to
GITHUB_OUTPUT. matrix is {"include": [{model, shard, shards, artifact}, ...]},
one row per generate job (see v3/gen/shards.py for the auto rule). The seed is never printed. It is made
from GITHUB_RUN_ID, GITHUB_RUN_ATTEMPT and 16 random bytes, and it is
published with the results after the run.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.gen import registry as R  # noqa: E402
from v3.gen import shards as SH  # noqa: E402
from v3.gen.generate import sample_plan  # noqa: E402
from v3.gen.prompts import PROTOCOLS  # noqa: E402
from v3.schema.candidate import is_id  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MAX_SAMPLES = 16
MAX_MODELS = 40
# GitHub runs at most 256 jobs from one matrix.
MAX_JOBS = 256


def known_models(root=ROOT):
    """Ids from v3/models.json first, then the frozen models.json and pool.json."""
    ids = []
    reg = Path(root) / "v3" / "models.json"
    if reg.is_file():
        ids += [row["id"] for row in json.loads(reg.read_text()).get("models", []) if "id" in row]
    for name in ("models.json", "pool.json"):
        path = Path(root) / name
        if path.is_file():
            ids += [row["id"] for row in json.loads(path.read_text()) if isinstance(row, dict) and "id" in row]
    return ids


def catalog_tasks(root=ROOT):
    cat = json.loads((Path(root) / "v3" / "tasks" / "catalog.json").read_text())
    return [t["id"] for t in cat["tasks"]]


def split(text):
    return [x.strip() for x in (text or "").split(",") if x.strip()]


RUNNERS = {"arm64": "ubuntu-24.04-arm", "x64": "ubuntu-26.04"}


def shard_hints(root=ROOT):
    reg = Path(root) / "v3" / "models.json"
    return R.seconds_per_attempt(R.load(reg)) if reg.is_file() else {}


def check(models, tasks, samples, protocol, n_predict, root=ROOT, runner="x64", shards="1"):
    """Return the clean plan or raise ValueError with every problem found.

    n_predict "model" means each model's registry value. runner picks the
    generate job's runner label (arm64 or x64). shards is auto or 1..8.
    """
    problems = []
    if runner not in RUNNERS:
        problems.append(f"unknown runner {runner!r} (arm64 or x64)")
    have = known_models(root)
    model_list = list(dict.fromkeys(split(models)))
    if not model_list:
        problems.append("no models given")
    for m in model_list:
        if not is_id(m) or m not in have:
            problems.append(f"unknown model {m!r} (not in v3/models.json, models.json or pool.json)")
    if len(model_list) > MAX_MODELS:
        problems.append(f"at most {MAX_MODELS} models per run")
    catalog = catalog_tasks(root)
    if (tasks or "").strip() == "all":
        task_list = catalog
    else:
        task_list = list(dict.fromkeys(split(tasks)))
        if not task_list:
            problems.append("no tasks given")
        for t in task_list:
            if t not in catalog:
                problems.append(f"unknown task {t!r} (not in v3/tasks/catalog.json)")
    try:
        k = int(samples)
        if not 1 <= k <= MAX_SAMPLES:
            raise ValueError
    except (TypeError, ValueError):
        problems.append(f"samples must be 1..{MAX_SAMPLES}")
        k = None
    if protocol not in PROTOCOLS:
        problems.append(f"unknown protocol {protocol!r}")
    if str(n_predict).strip() == "model":
        n = "model"
    else:
        try:
            n = int(n_predict)
            if not 64 <= n <= 8192:
                raise ValueError
        except (TypeError, ValueError):
            problems.append("n_predict must be 64..8192 or model")
            n = None
    try:
        SH.parse_spec(shards)
    except ValueError as exc:
        problems.append(str(exc))
    if problems:
        raise ValueError("; ".join(problems))
    rows = SH.matrix(model_list, shards, len(task_list), k, shard_hints(root))
    if len(rows) > MAX_JOBS:
        raise ValueError(f"{len(rows)} generate jobs; at most {MAX_JOBS}")
    if len({r["artifact"] for r in rows}) != len(rows):
        raise ValueError("two generate jobs would upload the same artifact name")
    return {"models": model_list, "tasks": task_list, "samples": k, "protocol": protocol, "n_predict": n,
            "runner": runner, "runner_label": RUNNERS[runner], "matrix": rows}


def hidden_seed(run_id, attempt, rand=None):
    rand = os.urandom(16) if rand is None else rand
    h = hashlib.sha256(f"{run_id}:{attempt}:".encode() + rand).digest()
    return int.from_bytes(h[:8], "big") & ((1 << 63) - 1)


def expected(models, tasks, samples):
    return {"models": list(models), "tasks": list(tasks),
            "samples": [s["sample_id"] for s in sample_plan(int(samples))]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    for name in ("--models", "--tasks", "--samples", "--protocol", "--n-predict"):
        c.add_argument(name, required=True)
    c.add_argument("--runner", default="x64")
    c.add_argument("--shards", default="1", help=f"auto or 1..{SH.MAX_SHARDS}")
    c.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT"))
    e = sub.add_parser("expected")
    e.add_argument("--models", required=True)
    e.add_argument("--tasks", required=True)
    e.add_argument("--samples", required=True, type=int)
    e.add_argument("--out", required=True, type=Path)
    args = ap.parse_args(argv)

    if args.cmd == "expected":
        spec = expected(split(args.models), split(args.tasks), args.samples)
        args.out.write_text(json.dumps(spec, indent=1) + "\n")
        return 0
    try:
        plan = check(args.models, args.tasks, args.samples, args.protocol, args.n_predict, runner=args.runner,
                     shards=args.shards)
    except ValueError as exc:
        print(f"bad inputs: {exc}", file=sys.stderr)
        return 2
    seed = hidden_seed(os.environ.get("GITHUB_RUN_ID", "local"), os.environ.get("GITHUB_RUN_ATTEMPT", "1"))
    lines = [f"models={json.dumps(plan['models'])}", f"tasks={','.join(plan['tasks'])}",
             f"samples={plan['samples']}", f"protocol={plan['protocol']}", f"n_predict={plan['n_predict']}",
             f"runner_label={plan['runner_label']}",
             f"matrix={json.dumps({'include': plan['matrix']}, separators=(',', ':'))}",
             f"seed={seed}"]
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    shown = {k: v for k, v in plan.items()}
    print(json.dumps(shown, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
