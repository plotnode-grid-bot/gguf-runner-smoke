#!/usr/bin/env python3
"""Plan a set-run and its rounds.

A round is (configuration, list of task ids): generate, then evaluate. The
next round gets the tasks still unsolved. A run walks down an ordered list of
configurations (a set from v3/sets, or an explicit list), one per round.

    python3 -m v3.rounds.planner plan-run (--set TYPE[:FAMILY] | --configs a,b,c) --tasks all|x,y \
        [--max-rounds 6] [--explore 0.10] [--github-output FILE]
    python3 -m v3.rounds.planner prepare --config ID --tasks JSON --round R --shards N \
        [--prev DIR] [--picked-by set] [--pick-probability 1] --out plan.json [--github-output FILE]
    python3 -m v3.rounds.planner shard --tasks JSON --shards N --index I

plan-run picks the configuration of every round slot (with exploration, see
below), checks the tasks, and picks the hidden seed exactly as v3/gen/plan.py
does. The seed goes to GITHUB_OUTPUT only, never to stdout.

prepare runs at the start of each round. For a repair configuration it reads
the earlier rounds' grades (through v3/rounds/repair.py and its allow-list)
and keeps only the tasks a repair prompt can be built for. A round with
nothing to attempt passes its tasks through unchanged.

Exploration (set runs only): with probability `explore` a round's
configuration is replaced by one drawn uniformly from the configurations
outside the set (and not already picked in this run). Each pick is logged
with picked_by ("set", "explore", or "benchmark" for an explicit list) and
its pick probability, so later analysis can weight explored rows by 1 / p.
No online learner yet.
"""
import argparse
import json
import os
import random
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.gen.plan import catalog_tasks, hidden_seed, split  # noqa: E402
from v3.rounds import configs as C  # noqa: E402
from v3.rounds.common import MAX_ROUNDS, ROOT, TASK_TYPE, write_outputs  # noqa: E402
from v3.schema.candidate import is_id  # noqa: E402

SETS_DIR = ROOT / "v3" / "sets"
DEFAULT_EXPLORE = 0.10
MAX_SHARDS = 8


# ---------------------------------------------------------------- picks

def set_members(spec, sets_dir=SETS_DIR):
    """Ordered configuration ids of a set. spec is TYPE or TYPE:FAMILY (default sub-key _all)."""
    task_type, _, family = spec.partition(":")
    family = family or "_all"
    if not is_id(task_type) or not (is_id(family) or family == "_all"):
        raise ValueError(f"bad set {spec!r}")
    path = Path(sets_dir) / f"{task_type}.json"
    if not path.is_file():
        raise ValueError(f"no set file {path.name}")
    data = json.loads(path.read_text(encoding="utf-8"))
    entry = (data.get("sets") or {}).get(family)
    if not isinstance(entry, dict) or not isinstance(entry.get("configs"), list) or not entry["configs"]:
        raise ValueError(f"set {spec} has no configurations")
    return list(entry["configs"]), data.get("version")


def picks(members, max_rounds, explore=0.0, pool=(), rng=None, picked_by="set"):
    """One pick per round slot: [{round, config, picked_by, pick_probability}].

    Slot i takes member i of the list, except that with probability explore it
    takes a configuration drawn uniformly from pool (minus the members and
    anything already picked). The member it replaces is not run in this run.
    """
    if not 0.0 <= explore <= 1.0:
        raise ValueError("explore must be 0..1")
    rng = rng or random.Random()
    members = list(dict.fromkeys(members))
    n = min(max_rounds, len(members), MAX_ROUNDS)
    out, used = [], set()
    for i in range(n):
        avail = [c for c in sorted(set(pool)) if c not in members and c not in used]
        if explore > 0 and avail and rng.random() < explore:
            cid = avail[rng.randrange(len(avail))]
            out.append({"round": i + 1, "config": cid, "picked_by": "explore",
                        "pick_probability": round(explore / len(avail), 6)})
        else:
            cid = members[i]
            p = 1.0 - explore if (explore > 0 and avail) else 1.0
            out.append({"round": i + 1, "config": cid, "picked_by": picked_by, "pick_probability": round(p, 6)})
        used.add(cid)
    return out


def resolve_tasks(spec, root=ROOT):
    catalog = catalog_tasks(root)
    if (spec or "").strip() == "all":
        return catalog
    tasks = list(dict.fromkeys(split(spec)))
    unknown = [t for t in tasks if t not in catalog]
    if not tasks or unknown:
        raise ValueError(f"unknown tasks: {', '.join(unknown) or '(none given)'}")
    return tasks


def plan_run(set_spec, configs, tasks, max_rounds, explore, config_dir=C.CONFIG_DIR, sets_dir=SETS_DIR, rng=None):
    if bool(set_spec) == bool(configs):
        raise ValueError("give exactly one of set or configs")
    if not 1 <= max_rounds <= MAX_ROUNDS:
        raise ValueError(f"max_rounds must be 1..{MAX_ROUNDS}")
    library = C.load_all(config_dir)
    if set_spec:
        members, version = set_members(set_spec, sets_dir)
        mode, by = "set", "set"
    else:
        members, version = list(dict.fromkeys(split(configs))), None
        mode, by, explore = "configs", "benchmark", 0.0
    unknown = [c for c in members if c not in library]
    if unknown:
        raise ValueError(f"unknown configurations: {', '.join(unknown)}")
    chosen = picks(members, max_rounds, explore, pool=library.keys(), rng=rng, picked_by=by)
    return {"mode": mode, "set": set_spec or None, "set_version": version, "members": members,
            "explore": explore, "picks": chosen, "tasks": resolve_tasks(tasks), "task_type": TASK_TYPE}


# ---------------------------------------------------------------- rounds

def unsolved(tasks, history):
    """Tasks not solved by any round in history ([{"solved": [...]}, ...]), in input order."""
    solved = set()
    for h in history:
        solved |= set(h.get("solved") or [])
    return [t for t in tasks if t not in solved]


def round_tasks(cfg, tasks_in, prev_root=None, round_no=1):
    """(attempted, skipped {task: reason}) for one round."""
    if cfg["kind"] != "repair":
        return list(tasks_in), {}
    if prev_root is None or round_no <= 1:
        return [], {t: "repair needs earlier rounds" for t in tasks_in}
    from v3.rounds.repair import plan_repairs
    chosen, skipped = plan_repairs(prev_root, round_no, tasks_in)
    return [t for t in tasks_in if t in chosen], skipped


def next_round(run_picks, tasks, history, configs, prev_root=None):
    """The next round, or {"done": reason}.

    run_picks: from picks(). history: earlier round records (with "solved").
    configs: {id: configuration}. A round whose configuration has nothing to
    attempt is still returned (with empty tasks): it is a slot that passes.
    """
    left = unsolved(tasks, history)
    if not left:
        return {"done": "every task is solved"}
    r = len(history) + 1
    if r > len(run_picks):
        return {"done": "no configurations left"}
    pick = run_picks[r - 1]
    cfg = configs[pick["config"]]
    attempted, skipped = round_tasks(cfg, left, prev_root, r)
    return {"round": r, "config": cfg["id"], "picked_by": pick["picked_by"],
            "pick_probability": pick["pick_probability"], "tasks_in": left, "attempted": attempted,
            "skipped": skipped}


def shard(tasks, shards, index):
    """Round robin split; shard index of shards."""
    if not 1 <= shards <= MAX_SHARDS or not 0 <= index < shards:
        raise ValueError("bad shard")
    return tasks[index::shards]


def parse_task_list(text):
    tasks = json.loads(text) if text.strip().startswith("[") else split(text)
    if not isinstance(tasks, list) or not all(is_id(t) for t in tasks):
        raise ValueError("tasks must be a JSON list of task ids")
    return list(dict.fromkeys(tasks))


def prepare(config_id, tasks_in, round_no, shards, prev_root=None, picked_by="set", pick_probability=1.0,
            run_id=None, config_dir=C.CONFIG_DIR):
    cfg = C.resolved(C.load(config_id, config_dir))
    if not 1 <= round_no <= MAX_ROUNDS:
        raise ValueError(f"round must be 1..{MAX_ROUNDS}")
    if picked_by not in ("set", "explore", "benchmark"):
        raise ValueError("bad picked_by")
    attempted, skipped = round_tasks(cfg, tasks_in, prev_root, round_no)
    n = min(max(1, shards), MAX_SHARDS, max(1, len(attempted)))
    return {"schema": "v3-round-plan-1", "run_id": run_id, "round": round_no, "config": cfg,
            "picked_by": picked_by, "pick_probability": float(pick_probability), "tasks_in": tasks_in,
            "attempted": attempted, "skipped": skipped, "shards": list(range(n)) if attempted else []}


# ---------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    pr = sub.add_parser("plan-run")
    pr.add_argument("--set", default="")
    pr.add_argument("--configs", default="")
    pr.add_argument("--tasks", required=True)
    pr.add_argument("--max-rounds", type=int, default=MAX_ROUNDS)
    pr.add_argument("--explore", type=float, default=DEFAULT_EXPLORE)
    pr.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT"))
    pp = sub.add_parser("prepare")
    pp.add_argument("--config", required=True)
    pp.add_argument("--tasks", required=True, help="JSON list or comma list")
    pp.add_argument("--round", required=True, type=int)
    pp.add_argument("--shards", type=int, default=1)
    pp.add_argument("--prev", type=Path, default=None)
    pp.add_argument("--picked-by", default="set")
    pp.add_argument("--pick-probability", type=float, default=1.0)
    pp.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID"))
    pp.add_argument("--out", required=True, type=Path)
    pp.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT"))
    sh = sub.add_parser("shard")
    sh.add_argument("--tasks", required=True)
    sh.add_argument("--shards", required=True, type=int)
    sh.add_argument("--index", required=True, type=int)
    args = ap.parse_args(argv)

    try:
        if args.cmd == "plan-run":
            run = plan_run(args.set.strip(), args.configs.strip(), args.tasks, args.max_rounds, args.explore)
            seed = hidden_seed(os.environ.get("GITHUB_RUN_ID", "local"), os.environ.get("GITHUB_RUN_ATTEMPT", "1"))
            outs = [("run", run), ("tasks", run["tasks"]), ("n_rounds", str(len(run["picks"])))]
            for i in range(1, MAX_ROUNDS + 1):
                p = run["picks"][i - 1] if i <= len(run["picks"]) else {}
                outs += [(f"c{i}", p.get("config", "")), (f"b{i}", p.get("picked_by", "")),
                         (f"q{i}", str(p.get("pick_probability", "")))]
            outs.append(("seed", str(seed)))
            write_outputs(args.github_output, outs)
            print(json.dumps(run, indent=1))
        elif args.cmd == "prepare":
            plan = prepare(args.config, parse_task_list(args.tasks), args.round, args.shards, args.prev,
                           args.picked_by, args.pick_probability, args.run_id)
            args.out.write_text(json.dumps(plan, indent=1, sort_keys=True) + "\n", encoding="utf-8")
            cfg = plan["config"]
            write_outputs(args.github_output, [
                ("model", cfg["model"]), ("kind", cfg["kind"]), ("samples", str(cfg["samples"])),
                ("runner_label", cfg["runner_label"]), ("attempted", plan["attempted"]),
                ("attempted_count", str(len(plan["attempted"]))), ("shards", plan["shards"]),
                ("passthrough", plan["tasks_in"]), ("passthrough_count", str(len(plan["tasks_in"])))])
            print(json.dumps({k: plan[k] for k in ("round", "attempted", "skipped", "shards")}, indent=1))
        else:
            print(",".join(shard(parse_task_list(args.tasks), args.shards, args.index)))
    except (ValueError, C.ConfigError, OSError) as exc:
        print(f"bad inputs: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
