#!/usr/bin/env python3
"""Evaluate every candidate record in a directory.

    python3 -m v3.eval.run_eval --candidates DIR --tasks DIR --out DIR \
        --sandbox docker|local --seed S [--cases N] [--jobs J] [--judge-cache DIR]

Writes OUT/grades/<model>/<task>/<sample_id>.json and OUT/evaluation.json.
OUT/grades must not exist yet, so old grades can never mix with new ones.
Candidate files are untrusted: anything unreadable is listed in the manifest
under "rejected" and gets no grade, which complete.py then reports as a gap.

The local sandbox is not a security boundary. Use it only for development.
"""
import argparse
import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.eval.evaluate import Evaluator, load_tasks  # noqa: E402
from v3.eval.hashing import ROOT, evaluator_hash  # noqa: E402
from v3.eval.sandbox import make_sandbox  # noqa: E402
from v3.schema.candidate import is_id  # noqa: E402

MAX_RECORD_BYTES = 2_000_000


def load_candidates(cand_dir: Path):
    """Return (records by key, rejected list). Keys are (model, task, sample_id)."""
    found, rejected = {}, []
    for path in sorted(cand_dir.rglob("*.json")):
        rel = path.relative_to(cand_dir).as_posix()
        try:
            if path.stat().st_size > MAX_RECORD_BYTES:
                raise ValueError("file too large")
            obj = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            rejected.append({"file": rel, "reason": f"unreadable: {str(exc)[:120]}"})
            continue
        if not isinstance(obj, dict) or not all(is_id(obj.get(k)) for k in ("model", "task", "sample_id")):
            rejected.append({"file": rel, "reason": "missing or bad model, task or sample_id"})
            continue
        key = (obj["model"], obj["task"], obj["sample_id"])
        found.setdefault(key, []).append((rel, obj))
    return found, rejected


def toolchain_versions(sandbox):
    import tempfile
    out = {}
    with tempfile.TemporaryDirectory(prefix="v3-ver-") as tmp:
        for tool in ("cargo", "rustc"):
            res = sandbox.build(Path(tmp), [tool, "--version"], 120)
            out[tool] = res.stdout.strip() if res.exit_code == 0 else None
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--candidates", required=True, type=Path)
    ap.add_argument("--tasks", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--sandbox", required=True, choices=("docker", "local"))
    ap.add_argument("--seed", required=True, type=int)
    ap.add_argument("--cases", type=int, default=None, help="hidden random cases; default: task.json cases")
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--taskkit", type=Path, default=ROOT / "v3" / "taskkit")
    ap.add_argument("--run-timeout", type=float, default=120)
    ap.add_argument("--judge-cache", type=Path, default=None,
                    help="where built judge binaries are kept, keyed by task hash (default: a temp dir)")
    ap.add_argument("--keep-hidden-failures", action="store_true",
                    help="store hidden failing inputs in grades (never publish those grades)")
    args = ap.parse_args(argv)

    grades_dir = args.out / "grades"
    if grades_dir.exists():
        ap.error(f"{grades_dir} already exists; use a fresh --out")
    if not (args.taskkit / "materialize.py").is_file():
        ap.error(f"no materialize.py in {args.taskkit}")
    if args.sandbox == "local":
        print("warning: local sandbox is not a security boundary", file=sys.stderr)

    tasks = load_tasks(args.tasks)
    sandbox = make_sandbox(args.sandbox)
    if hasattr(sandbox, "ensure_images"):
        for problem in sandbox.ensure_images():
            print(f"note: image source skipped: {problem}", file=sys.stderr)
    ev_hash = evaluator_hash(args.taskkit)
    ev = Evaluator(tasks, args.taskkit, sandbox, ev_hash, seed=args.seed, cases=args.cases,
                   run_timeout=args.run_timeout, keep_hidden_failures=args.keep_hidden_failures,
                   judge_cache=args.judge_cache)

    found, rejected = load_candidates(args.candidates)
    jobs = []
    for key in sorted(found):
        entries = found[key]
        if len(entries) > 1:
            rejected += [{"file": rel, "reason": "duplicate model/task/sample_id"} for rel, _ in entries]
            jobs.append((key, None))
        else:
            jobs.append((key, entries[0][1]))

    def work(job):
        key, rec = job
        if rec is None:
            grade, _ = ev.evaluate({"model": key[0], "task": key[1], "sample_id": key[2]})
            grade["detail"] = "duplicate candidate records"
        else:
            grade, _ = ev.evaluate(rec)
        path = grades_dir / key[0] / key[1] / f"{key[2]}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(grade, indent=1, sort_keys=True) + "\n")
        return key, grade["status"]

    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        results = sorted(pool.map(work, jobs))

    counts = Counter(status for _, status in results)
    per_model = {}
    for (model, _, _), status in results:
        per_model.setdefault(model, Counter())[status] += 1
    manifest = {
        "schema": "v3-evaluation-1",
        "evaluator_hash": ev_hash,
        "task_hashes": {t.id: t.hash for t in tasks.values()},
        "task_versions": {t.id: t.version for t in tasks.values()},
        "seed": args.seed,
        "cases": args.cases,
        "sandbox": sandbox.describe(),
        "toolchain": toolchain_versions(sandbox),
        "grades": len(results),
        "counts": dict(sorted(counts.items())),
        "per_model": {m: dict(sorted(c.items())) for m, c in sorted(per_model.items())},
        "rejected": sorted(rejected, key=lambda r: (r["file"], r["reason"])),
    }
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "evaluation.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"grades": len(results), "counts": manifest["counts"], "rejected": len(rejected)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
