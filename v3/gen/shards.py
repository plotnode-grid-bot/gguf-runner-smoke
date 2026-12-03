#!/usr/bin/env python3
"""Split one model's generation over several jobs, and join the parts again.

    python3 -m v3.gen.shards fold --root DIR

A shard is one generate job that does part of a model's tasks. The split is
by task: the task ids are sorted and dealt round robin, so shard i of n gets
sorted_ids[i::n]. Every sample of a task stays in the same shard, and each
shard gets a mix of families.

With one shard nothing changes: the generator writes gen/<model>/ as before.
With n > 1 shards, each job writes its candidates to candidates/<model>/ as
usual (the task lists do not overlap) and its own generation.json, prompts
and logs to gen/<model>/shards/s<i>/, so shard artifacts can be unpacked
into one folder without overwriting each other.

`fold` turns those shard folders into the one-model layout every later step
reads: gen/<model>/generation.json (combined) and gen/<model>/prompts/. The
combined file sums wall_s (runner-seconds over all shards), totals and
per_request, takes the rest from the lowest shard, and lists every shard
under "shards" plus the indexes it lacks under "shards_missing". A missing
shard is never filled in: its tasks have no candidates, so the completeness
check marks the model incomplete.

The auto rule (auto_count) picks the number of shards from a model's
seconds_per_attempt hint in v3/models.json, so that each shard's expected
generation time stays under TARGET_FRACTION of the generation deadline.
"""
import argparse
import json
import math
import shutil
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.schema.candidate import is_id  # noqa: E402

MAX_SHARDS = 8
# The generate step's --deadline-minutes in v3-run.yml.
DEADLINE_MINUTES = 280
# Aim for each shard to need at most this share of the deadline.
TARGET_FRACTION = 0.5
MAX_JSON_BYTES = 64_000_000
MAX_PROMPT_BYTES = 1_000_000


# ---------------------------------------------------------------- split

def split(task_ids, count, index):
    """Shard index of count: sorted ids dealt round robin."""
    if not (isinstance(count, int) and 1 <= count <= MAX_SHARDS and isinstance(index, int) and 0 <= index < count):
        raise ValueError(f"bad shard {index} of {count}")
    return sorted(task_ids)[index::count]


def auto_count(seconds_per_attempt, n_tasks, samples, deadline_minutes=DEADLINE_MINUTES,
               fraction=TARGET_FRACTION):
    """Shards for one model. No hint means 1."""
    if not isinstance(seconds_per_attempt, (int, float)) or isinstance(seconds_per_attempt, bool) \
            or seconds_per_attempt <= 0:
        return 1
    need = seconds_per_attempt * n_tasks * samples
    budget = deadline_minutes * 60 * fraction
    return max(1, min(MAX_SHARDS, math.ceil(need / budget), max(1, n_tasks)))


def parse_spec(spec):
    """'auto' or an integer 1..MAX_SHARDS. Raises ValueError."""
    text = str(spec).strip()
    if text == "auto":
        return "auto"
    try:
        n = int(text)
    except ValueError:
        n = 0
    if not 1 <= n <= MAX_SHARDS:
        raise ValueError(f"shards must be auto or 1..{MAX_SHARDS}")
    return n


def count_for(model, spec, n_tasks, samples, hints):
    """Shards for one model. A fixed count never exceeds the number of tasks."""
    spec = parse_spec(spec)
    if spec == "auto":
        return auto_count(hints.get(model), n_tasks, samples)
    return max(1, min(spec, n_tasks))


def artifact_name(model, index, count):
    """cand-<model> for one shard (as before), cand-<model>-s<i>of<n> otherwise."""
    return f"cand-{model}" if count == 1 else f"cand-{model}-s{index}of{count}"


def matrix(models, spec, n_tasks, samples, hints):
    """The generate job matrix rows: model, shard, shards, artifact."""
    rows = []
    for m in models:
        n = count_for(m, spec, n_tasks, samples, hints)
        rows += [{"model": m, "shard": i, "shards": n, "artifact": artifact_name(m, i, n)} for i in range(n)]
    return rows


def gen_dir(out, model, index=0, count=1):
    """Where one generate job writes generation.json, prompts and logs."""
    base = Path(out) / "gen" / model
    return base if count == 1 else base / "shards" / f"s{index}"


# ---------------------------------------------------------------- fold

def _read_json(path):
    try:
        path = Path(path)
        if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_JSON_BYTES:
            return None
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _shard_of(doc):
    s = doc.get("shard") if isinstance(doc, dict) else None
    if not isinstance(s, dict):
        return None
    i, n = s.get("index"), s.get("count")
    if isinstance(i, int) and isinstance(n, int) and not isinstance(i, bool) and not isinstance(n, bool) \
            and 2 <= n <= MAX_SHARDS and 0 <= i < n:
        return i, n
    return None


def combine(docs, model):
    """One generation.json from shard generation.json files. Returns (doc, problems)."""
    problems = []
    good = {}
    count = None
    for d in docs:
        sh = _shard_of(d)
        if sh is None or d.get("model") != model:
            problems.append("a shard generation.json without a valid shard or with another model")
            continue
        i, n = sh
        count = n if count is None else count
        if n != count:
            problems.append(f"shard {i} says {n} shards, others say {count}")
            continue
        if i in good:
            problems.append(f"shard {i} twice")
            continue
        good[i] = d
    if not good:
        return None, problems
    order = sorted(good)
    first = good[order[0]]
    out = {k: v for k, v in first.items() if k != "shard"}
    out["tasks"] = sorted({t for i in order for t in (good[i].get("tasks") or []) if is_id(t)})
    out["per_request"] = [r for i in order for r in (good[i].get("per_request") or []) if isinstance(r, dict)]
    walls = [good[i]["wall_s"] for i in order if _num(good[i].get("wall_s"))]
    out["wall_s"] = round(sum(walls), 3)
    out["wall_s_max"] = round(max(walls), 3) if walls else None
    starts = [good[i]["started_at"] for i in order if isinstance(good[i].get("started_at"), str)]
    out["started_at"] = min(starts) if starts else None
    totals = {}
    for i in order:
        for k, v in (good[i].get("totals") or {}).items():
            if k == "by_stop_reason" and isinstance(v, dict):
                acc = totals.setdefault(k, {})
                for reason, n in v.items():
                    if _num(n):
                        acc[reason] = acc.get(reason, 0) + n
            elif _num(v):
                totals[k] = totals.get(k, 0) + v
    out["totals"] = totals
    paths = {}
    for i in order:
        for k, v in (good[i].get("paths_used") or {}).items():
            if _num(v):
                paths[k] = paths.get(k, 0) + v
    out["paths_used"] = paths
    out["server_error"] = next((good[i].get("server_error") for i in order if good[i].get("server_error")), None)
    out["telemetry"] = None
    out["shard_count"] = count
    out["shards_missing"] = [i for i in range(count) if i not in good]
    out["shards"] = []
    for i in order:
        d = good[i]
        machine = d.get("machine") if isinstance(d.get("machine"), dict) else {}
        out["shards"].append({
            "index": i, "tasks": (d.get("shard") or {}).get("tasks"), "wall_s": d.get("wall_s"),
            "started_at": d.get("started_at"), "arch": d.get("arch"), "cpu": machine.get("cpu"),
            "parallel": d.get("parallel"), "server_error": d.get("server_error"), "totals": d.get("totals"),
            "telemetry": d.get("telemetry")})
    return out, problems


def fold(root):
    """Fold every gen/<model>/shards/ under root into gen/<model>/. Returns a report."""
    root = Path(root)
    report = {}
    gen = root / "gen"
    if not gen.is_dir():
        return report
    for mdir in sorted(gen.iterdir()):
        sdir = mdir / "shards"
        if not is_id(mdir.name) or mdir.is_symlink() or not sdir.is_dir() or sdir.is_symlink():
            continue
        model = mdir.name
        rep = {"problems": []}
        if (mdir / "generation.json").exists():
            rep["problems"].append("gen/<model>/generation.json and shards both present; left as is")
            report[model] = rep
            continue
        docs = []
        for d in sorted(sdir.iterdir()):
            if d.is_symlink() or not d.is_dir():
                continue
            doc = _read_json(d / "generation.json")
            if doc is None:
                rep["problems"].append(f"{d.name}: no readable generation.json")
                continue
            if _shard_of(doc) is None or d.name != f"s{_shard_of(doc)[0]}":
                rep["problems"].append(f"{d.name}: folder does not match its shard index")
                continue
            docs.append(doc)
            pdir = d / "prompts"
            if pdir.is_dir() and not pdir.is_symlink():
                for p in sorted(pdir.glob("*.txt")):
                    if is_id(p.stem) and p.is_file() and not p.is_symlink() and p.stat().st_size <= MAX_PROMPT_BYTES:
                        dst = mdir / "prompts" / p.name
                        if not dst.exists():
                            dst.parent.mkdir(exist_ok=True)
                            shutil.copyfile(p, dst)
        doc, problems = combine(docs, model)
        rep["problems"] += problems
        if doc is not None:
            (mdir / "generation.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n",
                                                  encoding="utf-8")
            rep.update(shard_count=doc["shard_count"], shards_missing=doc["shards_missing"])
        else:
            rep["problems"].append("no shard generation.json; the model has no generation summary")
        report[model] = rep
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fold")
    f.add_argument("--root", required=True, type=Path)
    args = ap.parse_args(argv)
    print(json.dumps(fold(args.root), indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
