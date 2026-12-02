#!/usr/bin/env python3
"""Assemble the published folder of a set-run.

    python3 -m v3.rounds.publish --rounds DIR --dest results/v3/<run_id> --run-id ID \
        [--log results/v3/log/attempts-<run_id>.jsonl] [--sha SHA] [--run-json JSON]

DIR holds the run's r<N>-eval and r<N>-plan artifacts. Written:

    <dest>/round-<N>/...      per round: grades, candidates, generation, board, round.json
                              (the same file set v3-run publishes, via v3.board.assemble)
    <dest>/round-<N>/plan.json  for a round that had nothing to attempt
    <dest>/run.json           the run plan (mode, set, picks, explore)
    <dest>/outcomes.json      per task: solved or not, in which round, by which configuration
    <dest>/attempts.jsonl     the outcome log rows of this run
    <dest>/board.md, board.json
    <log>                     the same rows, for results/v3/log/

Everything read is data. Only files with expected names and shapes are copied.
"""
import argparse
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.board.assemble import plan_copies  # noqa: E402
from v3.board.stats import wilson  # noqa: E402
from v3.rounds.common import find_plans, find_rounds, load_catalog, read_json  # noqa: E402
from v3.rounds.log import rows_for_rounds, write_rows  # noqa: E402
from v3.rounds.merge import outcomes  # noqa: E402
from v3.schema.candidate import is_id  # noqa: E402

RUN_KEYS = ("mode", "set", "set_version", "members", "explore", "picks", "tasks", "task_type")


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def round_summary(r, d, meta):
    gen = read_json(d / "incoming" / "gen" / meta["config"]["model"] / "generation.json") or {} if d else {}
    ev = read_json(d / "eval" / "evaluation.json") or {} if d else {}
    totals = gen.get("totals") if isinstance(gen.get("totals"), dict) else {}
    return {"round": r, "config": meta["config"]["id"], "model": meta["config"]["model"],
            "kind": meta["config"].get("kind"), "picked_by": meta.get("picked_by"),
            "pick_probability": meta.get("pick_probability"), "tasks_in": len(meta.get("tasks_in") or []),
            "attempted": len(meta.get("attempted") or []), "solved": len(meta.get("solved") or []),
            "status_counts": meta.get("status_counts") or {}, "runner_seconds": _num(gen.get("wall_s")),
            "generated_tokens": _num(totals.get("generated_tokens")), "arch": gen.get("arch"),
            "seed": _num(ev.get("seed")), "evaluator_hash": ev.get("evaluator_hash"),
            "skipped": len(meta.get("skipped") or {})}


def build_board(run_id, sha, run, rounds_info, outc, catalog):
    solved, total = outc["solved"], outc["total"]
    lo, hi = wilson(solved, total) if total else (0.0, 1.0)
    secs = sum(r["runner_seconds"] or 0 for r in rounds_info)
    per_hour = round(solved / (secs / 3600), 3) if secs else None
    seeds = sorted({r["seed"] for r in rounds_info if r["seed"] is not None})
    hashes = sorted({r["evaluator_hash"] for r in rounds_info if r["evaluator_hash"]})
    return {"schema": "v3-set-board-1", "run_id": run_id, "sha": sha, "run": run, "rounds": rounds_info,
            "solved": solved, "total": total, "solved_rate": {"x": solved, "n": total, "low": round(lo, 4),
                                                               "high": round(hi, 4)},
            "runner_seconds": round(secs, 3), "accepted_tasks_per_runner_hour": per_hour,
            "hidden_seeds": seeds, "evaluator_hashes": hashes, "suite_hash": catalog.get("suite_hash"),
            "tasks": [{k: o[k] for k in ("task", "solved", "round", "config", "sample_id", "attempts",
                                         "attempts_to_solve", "tokens_to_solve")}
                      | {"family": (catalog["tasks"].get(o["task"]) or {}).get("family")} for o in outc["tasks"]]}


def _na(v):
    return "n/a" if v is None else str(v)


def render_md(b):
    run = b.get("run") or {}
    out = [f"# v3 set-run {b['run_id']}", "",
           f"- commit: `{_na(b['sha'])}`",
           f"- mode: {_na(run.get('mode'))}; set: {_na(run.get('set'))} (version {_na(run.get('set_version'))}); "
           f"explore: {_na(run.get('explore'))}",
           f"- hidden seed: {', '.join(str(s) for s in b['hidden_seeds']) or 'n/a'}",
           f"- evaluator hash: {', '.join(f'`{h}`' for h in b['evaluator_hashes']) or 'n/a'}",
           f"- suite hash: `{_na(b['suite_hash'])}`",
           f"- solved: {b['solved']} of {b['total']} tasks (95% interval {b['solved_rate']['low']:.2f} to "
           f"{b['solved_rate']['high']:.2f})",
           f"- generation runner time: {b['runner_seconds'] / 3600:.3f} h; accepted tasks per runner-hour: "
           f"{_na(b['accepted_tasks_per_runner_hour'])}", "",
           "Runner time counts generation jobs only (all shards), not evaluation.", "",
           "## Rounds", "",
           "| round | configuration | picked by | p | tasks in | attempted | solved | runner s | generated tokens | statuses |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in b["rounds"]:
        st = ", ".join(f"{k} {v}" for k, v in sorted(r["status_counts"].items())) or "-"
        if r["skipped"] and not r["attempted"]:
            st = f"nothing to attempt ({r['skipped']} skipped)"
        out.append(f"| {r['round']} | {r['config']} | {_na(r['picked_by'])} | {_na(r['pick_probability'])} | "
                   f"{r['tasks_in']} | {r['attempted']} | {r['solved']} | {_na(r['runner_seconds'])} | "
                   f"{_na(r['generated_tokens'])} | {st} |")
    out += ["", "## Tasks", "", "| task | family | solved in round | by | sample | attempts to solve | tokens to solve | attempts |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for t in b["tasks"]:
        out.append(f"| {t['task']} | {_na(t['family'])} | {_na(t['round'])} | {_na(t['config'])} | "
                   f"{_na(t['sample_id'])} | {_na(t['attempts_to_solve'])} | {_na(t['tokens_to_solve'])} | "
                   f"{t['attempts']} |")
    return "\n".join(out) + "\n"


def publish(rounds_root, dest, run_id, log_path=None, sha=None, run=None, catalog=None):
    catalog = catalog or load_catalog()
    dest = Path(dest)
    rounds = find_rounds(rounds_root)
    plans = find_plans(rounds_root)
    infos = []
    for r in sorted(set(rounds) | set(plans)):
        rdest = dest / f"round-{r}"
        rdest.mkdir(parents=True, exist_ok=True)
        if r in rounds:
            d = rounds[r]
            copies, _ = plan_copies(d / "incoming", d / "eval")
            for src, rel in copies:
                (rdest / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, rdest / rel)
            shutil.copyfile(d / "round.json", rdest / "round.json")
            meta = read_json(d / "round.json")
            infos.append(round_summary(r, d, meta))
        else:
            meta = plans[r]
            (rdest / "plan.json").write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n")
            infos.append(round_summary(r, None, meta))
    run = {k: run.get(k) for k in RUN_KEYS} if isinstance(run, dict) else None
    tasks = list(run["tasks"]) if run and isinstance(run.get("tasks"), list) else None
    outc = outcomes(rounds_root, tasks)
    rows = rows_for_rounds(rounds_root, run_id, catalog)
    board = build_board(run_id, sha, run, infos, outc, catalog)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "run.json").write_text(json.dumps(run, indent=1, sort_keys=True) + "\n")
    (dest / "outcomes.json").write_text(json.dumps(outc, indent=1, sort_keys=True) + "\n")
    (dest / "board.json").write_text(json.dumps(board, indent=1, sort_keys=True) + "\n")
    (dest / "board.md").write_text(render_md(board))
    write_rows(dest / "attempts.jsonl", rows)
    if log_path:
        write_rows(log_path, rows)
    return {"rounds": len(infos), "rows": len(rows), "solved": outc["solved"], "total": outc["total"]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rounds", required=True, type=Path)
    ap.add_argument("--dest", required=True, type=Path)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--log", type=Path, default=None)
    ap.add_argument("--sha", default=None)
    ap.add_argument("--run-json", default=None, help="the plan-run output (JSON)")
    args = ap.parse_args(argv)
    if not is_id(args.run_id):
        ap.error("bad run id")
    run = None
    if args.run_json:
        try:
            run = json.loads(args.run_json)
        except ValueError:
            run = None
    print(json.dumps(publish(args.rounds, args.dest, args.run_id, args.log, args.sha, run)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
