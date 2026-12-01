#!/usr/bin/env python3
"""Decide whether one challenger replaces one roster model.

Tests decide. Generation rate is used only when tasks and tests tie, and only
if the challenger is faster by SPEED_MARGIN. A missing rate never swaps anyone.
The leaderboard still reports a quality tie as a tie. This rule is only for
which eight stay in models.json.
"""
import json
import sys
from pathlib import Path

SPEED_MARGIN = 1.05


def better(challenger, incumbent):
    ct = challenger["tasks_passed"]
    it = incumbent["tasks_passed"]
    if ct != it:
        return (ct > it), "more tasks passed" if ct > it else "fewer tasks passed"
    cp = challenger["tests_passed"]
    ip = incumbent["tests_passed"]
    if cp != ip:
        return (cp > ip), "more tests passed" if cp > ip else "fewer tests passed"
    cg = challenger.get("gen_tps")
    ig = incumbent.get("gen_tps")
    if not isinstance(cg, (int, float)) or not isinstance(ig, (int, float)) or ig <= 0:
        return False, "quality tie and generation rate missing; incumbent stays"
    if cg > ig * SPEED_MARGIN:
        return True, f"same tests and generation rate {cg} > {ig} * {SPEED_MARGIN}"
    return False, "quality tie and not faster by the margin; incumbent stays"


def pick_slot(rows):
    """Weakest roster row. Fewer tasks, then fewer tests, then slower, then id."""

    def key(row):
        rate = row.get("gen_tps")
        slow = rate if isinstance(rate, (int, float)) else 1e18
        return (row["tasks_passed"], row["tests_passed"], slow, row["id"])

    if not rows:
        raise ValueError("no roster rows")
    return sorted(rows, key=key)[0]["id"]


def apply_swap(models, pool, replace_id, challenger_id):
    models = [dict(m) for m in models]
    pool = [dict(m) for m in pool]
    challengers = [m for m in pool if m["id"] == challenger_id]
    if len(challengers) != 1:
        raise ValueError(f"challenger {challenger_id} not in pool")
    challenger = challengers[0]
    hits = [i for i, m in enumerate(models) if m["id"] == replace_id]
    if len(hits) != 1:
        raise ValueError(f"roster id {replace_id} not in models.json")
    incumbent = models[hits[0]]
    if not incumbent.get("wave"):
        incumbent["wave"] = "rest"
    if not challenger.get("wave"):
        challenger["wave"] = incumbent["wave"]
    models[hits[0]] = {k: challenger[k] for k in ("id", "wave", "family", "license", "repo", "file")}
    pool = [m for m in pool if m["id"] != challenger_id]
    pool.append({k: incumbent[k] for k in ("id", "wave", "family", "license", "repo", "file")})
    pool.sort(key=lambda m: m["id"])
    return models, pool


def main():
    command = sys.argv[1]
    if command == "pick":
        board = json.loads(Path(sys.argv[2]).read_text())
        print(pick_slot(board["rows"]))
        return
    if command == "decide":
        incumbent = json.loads(sys.argv[2])
        challenger = json.loads(sys.argv[3])
        accept, reason = better(challenger, incumbent)
        print(json.dumps({"accept": accept, "reason": reason}))
        return
    if command == "apply":
        root = Path(sys.argv[2])
        replace_id, challenger_id = sys.argv[3], sys.argv[4]
        models = json.loads((root / "models.json").read_text())
        pool = json.loads((root / "pool.json").read_text())
        models, pool = apply_swap(models, pool, replace_id, challenger_id)
        (root / "models.json").write_text(json.dumps(models, indent=2) + "\n")
        (root / "pool.json").write_text(json.dumps(pool, indent=2) + "\n")
        return
    raise SystemExit(f"unknown command {command}")


if __name__ == "__main__":
    main()
