#!/usr/bin/env python3
"""Plan a mutant-killer run: check the workflow inputs and pick the mutants.

    python3 -m v3.realwork.plan_mutants check --models a,b [--count 16 | --ids x,y] --samples K \
        --runner arm64|x64 [--commit SHA] [--github-output FILE]
    python3 -m v3.realwork.plan_mutants expected --models a,b --ids x,y --samples K --out FILE

Mutants come from data/triage.json (the kept list). With --count the pick is
deterministic:
  1. a first-experiment filter (realwork README): function of 40 lines or
     fewer, prompt of 1,600 tokens or fewer, a binary operator, a whole-body
     replacement or a deleted match arm, not in image.rs, at most one mutant
     per source line;
  2. per crate quotas: half privacy-gate, a quarter flynn, a quarter sshsig
     (any shortfall is filled from the other crates);
  3. inside a crate, mutants with a hand-proven kill (examples/) first, so the
     run has a known ceiling, then by task id.
Before the pick, the trusted pre-filter (prefilter.py, data/prefilter.json)
removes mutants no test can kill or prove: "unprovable" (const fn needed by a
const context; accept.py --preflight) and "likely_equivalent" (the suite
passes on the mutant and a bounded differential check finds no input that
tells it apart). The plan output records the pre-filter's method and counts.
The pre-filter must be for the pinned commit and must cover every kept
mutant; nothing is dropped on a model's say-so.
The commit defaults to the pinned commit in data/target.json. Another commit
is allowed, but the task records only match the pinned one: the evaluator
then marks every task whose code changed as infra (stale).
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.gen.plan import RUNNERS, known_models, split  # noqa: E402
from v3.gen.generate import sample_plan  # noqa: E402
from v3.schema.candidate import is_id  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
MAX_SAMPLES = 16
MAX_COUNT = 64
MAX_MODELS = 12
QUOTA = (("privacy-gate", 0.5), ("flynn", 0.25), ("sshsig", 0.25))
GENRES = ("BinaryOperator", "FnValue", "MatchArm")


def eligible(row):
    return (row["fn_lines"] <= 40 and row["prompt_tokens"] <= 1600 and row["genre"] in GENRES
            and not row["file"].endswith("image.rs") and not row["file"].endswith("main.rs"))


def prefilter_problems(prefilter, kept, target):
    """Reasons the pre-filter cannot be used for this plan (empty when fine)."""
    if prefilter is None:
        return ["no pre-filter (data/prefilter.json); run python3 -m v3.realwork.prefilter first"]
    out = []
    if prefilter.get("commit") != target["commit"]:
        out.append(f"the pre-filter is for commit {prefilter.get('commit')}, the pinned commit is {target['commit']}")
    checked = {e["id"] for e in prefilter.get("entries", [])}
    missing = [k["id"] for k in kept if k["id"] not in checked]
    if missing:
        out.append(f"{len(missing)} kept mutants were not checked by the pre-filter (e.g. {missing[0]})")
    return out


def select(kept, count, dropped=()):
    """Deterministic pick of `count` mutants from the triage kept list, minus the pre-filter's drops."""
    dropped = set(dropped)
    kept = [r for r in kept if r["id"] not in dropped]
    pool, seen_lines = [], set()
    order = sorted(kept, key=lambda r: (r["proven_by"] is None, r["id"]))
    for row in order:
        if not eligible(row):
            continue
        key = (row["file"], row["line"])
        if key in seen_lines:
            continue
        seen_lines.add(key)
        pool.append(row)
    by_pkg = {}
    for row in pool:
        by_pkg.setdefault(row["package"], []).append(row)
    picked = []
    for pkg, share in QUOTA:
        picked += by_pkg.get(pkg, [])[:int(round(count * share))]
    rest = [r for r in pool if r not in picked]
    picked += rest[:max(0, count - len(picked))]
    return [r["id"] for r in picked[:count]]


def check(models, count, ids, samples, runner, commit, root=None, triage=None, target=None, prefilter=None):
    problems = []
    triage = triage or json.loads((DATA / "triage.json").read_text())
    target = target or json.loads((DATA / "target.json").read_text())
    if prefilter is None and (DATA / "prefilter.json").is_file():
        prefilter = json.loads((DATA / "prefilter.json").read_text())
    kept = {r["id"]: r for r in triage["kept"]}
    problems += prefilter_problems(prefilter, triage["kept"], target)
    dropped = {d["id"]: d for d in (prefilter or {}).get("dropped", [])}
    if runner not in RUNNERS:
        problems.append(f"unknown runner {runner!r} (arm64 or x64)")
    have = known_models(root) if root else known_models()
    model_list = list(dict.fromkeys(split(models)))
    if not model_list:
        problems.append("no models given")
    for m in model_list:
        if not is_id(m) or m not in have:
            problems.append(f"unknown model {m!r}")
    if len(model_list) > MAX_MODELS:
        problems.append(f"at most {MAX_MODELS} models per run")
    id_list = list(dict.fromkeys(split(ids)))
    if id_list:
        for t in id_list:
            if t not in kept:
                problems.append(f"unknown or dropped mutant {t!r} (not in the triage kept list)")
            elif t in dropped:
                problems.append(f"mutant {t!r} was dropped by the pre-filter ({dropped[t]['reason']})")
    else:
        try:
            n = int(count)
            if not 1 <= n <= MAX_COUNT:
                raise ValueError
            id_list = select(triage["kept"], n, dropped)
        except (TypeError, ValueError):
            problems.append(f"count must be 1..{MAX_COUNT}")
    try:
        k = int(samples)
        if not 1 <= k <= MAX_SAMPLES:
            raise ValueError
    except (TypeError, ValueError):
        problems.append(f"samples must be 1..{MAX_SAMPLES}")
        k = None
    commit = (commit or "").strip() or target["commit"]
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        problems.append("commit must be a full 40-character sha")
    if problems:
        raise ValueError("; ".join(problems))
    return {"models": model_list, "ids": id_list, "samples": k, "runner": runner,
            "runner_label": RUNNERS[runner], "commit": commit, "pinned": commit == target["commit"],
            "repo": target["repo"],
            "prefilter": {"commit": prefilter["commit"], "method": prefilter["method"], "counts": prefilter["counts"],
                          "dropped": sorted(dropped)}}


def expected(models, ids, samples):
    return {"models": list(models), "tasks": list(ids), "samples": [s["sample_id"] for s in sample_plan(int(samples))]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--models", required=True)
    c.add_argument("--count", default="16")
    c.add_argument("--ids", default="")
    c.add_argument("--samples", required=True)
    c.add_argument("--runner", default="arm64")
    c.add_argument("--commit", default="")
    c.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT"))
    e = sub.add_parser("expected")
    e.add_argument("--models", required=True)
    e.add_argument("--ids", required=True)
    e.add_argument("--samples", required=True, type=int)
    e.add_argument("--out", required=True, type=Path)
    args = ap.parse_args(argv)
    if args.cmd == "expected":
        args.out.write_text(json.dumps(expected(split(args.models), split(args.ids), args.samples), indent=1) + "\n")
        return 0
    try:
        plan = check(args.models, args.count, args.ids, args.samples, args.runner, args.commit)
    except ValueError as exc:
        print(f"bad inputs: {exc}", file=sys.stderr)
        return 2
    lines = [f"models={json.dumps(plan['models'])}", f"ids={','.join(plan['ids'])}", f"samples={plan['samples']}",
             f"runner_label={plan['runner_label']}", f"commit={plan['commit']}", f"repo={plan['repo']}"]
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    print(json.dumps(plan, indent=1))
    if not plan["pinned"]:
        print("warning: commit is not the pinned one; stale task records will be graded infra", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
