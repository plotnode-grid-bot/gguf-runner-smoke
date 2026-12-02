#!/usr/bin/env python3
"""Per-round results and per-task outcomes of a set-run.

    python3 -m v3.rounds.merge round-result --plan plan.json --grades DIR --out round.json \
        [--github-output FILE]
    python3 -m v3.rounds.merge outcomes --rounds DIR [--out outcomes.json]

round-result runs in a round's evaluate job. It writes round.json (the plan
plus what was solved) and gives the workflow the unsolved task list.

outcomes combines every round of a run: for each task, whether it was solved,
in which round, by which configuration and sample, and the attempts and
tokens spent on it up to then and in total.
"""
import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.rounds.common import find_plans, find_rounds, grade_files, read_json, sample_index, write_outputs  # noqa: E402
from v3.schema.candidate import CandidateError, validate_candidate  # noqa: E402
from v3.schema.grade import GradeError, validate_grade  # noqa: E402

ROUND_SCHEMA = "v3-round-1"
OUTCOMES_SCHEMA = "v3-outcomes-1"


def load_grade(path):
    try:
        return validate_grade(read_json(path, 5_000_000))
    except GradeError:
        return None


def round_record(plan, grades_dir):
    """round.json: the plan, plus the solved and unsolved tasks and status counts."""
    model = plan["config"]["model"]
    attempted = set(plan["attempted"])
    solved, counts = set(), Counter()
    for task, sid, path in grade_files(grades_dir, model, attempted):
        g = load_grade(path)
        if g is None or (g["candidate"]["task"], g["candidate"]["sample_id"]) != (task, sid):
            counts["unreadable"] += 1
            continue
        counts[g["status"]] += 1
        if g["status"] == "pass":
            solved.add(task)
    rec = dict(plan, schema=ROUND_SCHEMA)
    rec["solved"] = [t for t in plan["attempted"] if t in solved]
    rec["unsolved"] = [t for t in plan["tasks_in"] if t not in solved]
    rec["status_counts"] = dict(sorted(counts.items()))
    return rec


def round_attempts(round_dir):
    """Every expected attempt of one round folder, as dicts (grade and candidate facts, never sources).

    Expected cells come from eval/expected.json; a cell without a valid grade
    is status "missing".
    """
    meta = read_json(Path(round_dir) / "round.json") or {}
    model = meta["config"]["model"]
    expected = read_json(Path(round_dir) / "eval" / "expected.json") or {}
    tasks = [t for t in expected.get("tasks") or meta.get("attempted") or []]
    samples = list(expected.get("samples") or [])
    gdir = Path(round_dir) / "eval" / "grades" / model
    cdir = Path(round_dir) / "incoming" / "candidates" / model
    out = []
    for task in tasks:
        for sid in samples:
            g = load_grade(gdir / task / f"{sid}.json")
            if g is not None and (g["candidate"]["task"], g["candidate"]["sample_id"]) != (task, sid):
                g = None
            c = None
            raw = read_json(cdir / task / f"{sid}.json", 2_500_000)
            try:
                c = validate_candidate(raw) if raw is not None else None
            except CandidateError:
                c = None
            out.append({"task": task, "sample_id": sid, "grade": g, "cand": c,
                        "cand_extra": raw if isinstance(raw, dict) else {}})
    return meta, out


def tokens_of(cand):
    t = (cand or {}).get("tokens") or {}
    return (t.get("prompt") if isinstance(t.get("prompt"), int) else None,
            t.get("generated") if isinstance(t.get("generated"), int) else None)


def outcomes(rounds_root, tasks=None):
    rounds = find_rounds(rounds_root)
    plans = find_plans(rounds_root)
    per_round = {}
    for r, d in rounds.items():
        per_round[r] = round_attempts(d)
    if tasks is None:
        first = per_round[min(per_round)][0] if per_round else (plans[min(plans)] if plans else {})
        tasks = list(first.get("tasks_in") or [])
    result = {}
    for t in tasks:
        result[t] = {"task": t, "solved": False, "round": None, "config": None, "sample_id": None,
                     "attempts": 0, "attempts_to_solve": None, "tokens_prompt": 0, "tokens_generated": 0,
                     "tokens_to_solve": None, "rounds": []}
    for r in sorted(set(per_round) | set(plans)):
        if r in per_round:
            meta, atts = per_round[r]
        else:
            meta, atts = plans[r], []
        cid = meta["config"]["id"]
        by_task = {}
        for a in atts:
            by_task.setdefault(a["task"], []).append(a)
        for t, rows in by_task.items():
            if t not in result:
                continue
            o = result[t]
            rows.sort(key=lambda a: (sample_index(a["sample_id"]) is None, sample_index(a["sample_id"]) or 0))
            passed = [a for a in rows if a["grade"] and a["grade"]["status"] == "pass"]
            statuses = Counter(a["grade"]["status"] if a["grade"] else "missing" for a in rows)
            tp = sum(tokens_of(a["cand"])[0] or 0 for a in rows)
            tg = sum(tokens_of(a["cand"])[1] or 0 for a in rows)
            o["rounds"].append({"round": r, "config": cid, "attempts": len(rows), "accepted": len(passed),
                                "statuses": dict(sorted(statuses.items())), "tokens_prompt": tp,
                                "tokens_generated": tg})
            o["attempts"] += len(rows)
            o["tokens_prompt"] += tp
            o["tokens_generated"] += tg
            if passed and not o["solved"]:
                o.update(solved=True, round=r, config=cid, sample_id=passed[0]["sample_id"],
                         attempts_to_solve=o["attempts"], tokens_to_solve=o["tokens_prompt"] + o["tokens_generated"])
        for t in meta.get("skipped") or {}:
            if t in result and not any(x["round"] == r for x in result[t]["rounds"]):
                result[t]["rounds"].append({"round": r, "config": cid, "attempts": 0, "accepted": 0,
                                            "skipped": meta["skipped"][t]})
    solved = [t for t in tasks if result[t]["solved"]]
    return {"schema": OUTCOMES_SCHEMA, "tasks": [result[t] for t in tasks], "solved": len(solved),
            "total": len(tasks), "rounds": sorted(set(per_round) | set(plans))}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    rr = sub.add_parser("round-result")
    rr.add_argument("--plan", required=True, type=Path)
    rr.add_argument("--grades", required=True, type=Path)
    rr.add_argument("--out", required=True, type=Path)
    rr.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT"))
    oc = sub.add_parser("outcomes")
    oc.add_argument("--rounds", required=True, type=Path)
    oc.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)
    if args.cmd == "round-result":
        plan = read_json(args.plan)
        if not isinstance(plan, dict) or "config" not in plan:
            print("no readable plan", file=sys.stderr)
            return 2
        rec = round_record(plan, args.grades)
        args.out.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n")
        write_outputs(args.github_output, [("unsolved", rec["unsolved"]),
                                           ("unsolved_count", str(len(rec["unsolved"]))),
                                           ("solved_count", str(len(rec["solved"])))])
        print(json.dumps({"solved": rec["solved"], "unsolved": len(rec["unsolved"]),
                          "status_counts": rec["status_counts"]}, indent=1))
        return 0
    res = outcomes(args.rounds)
    text = json.dumps(res, indent=1, sort_keys=True) + "\n"
    if args.out:
        args.out.write_text(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
