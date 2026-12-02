#!/usr/bin/env python3
"""Build sets from the outcome log (offline).

    python3 -m v3.sets.build_sets [--log results/v3/log] [--task-type write-function]
        [--out v3/sets/<type>.json] [--report v3/sets/<type>.md] [--bootstrap 1000] [--seed 1]

A set is an ordered list of up to 8 configurations for one task type (and
one task family, or "_all"). A set-run walks down it: each configuration
gets the tasks the earlier ones left unsolved.

How a set is chosen, per task type and family:

1. Rows: the log rows of this task type whose task hash (the evaluator's
   hash of the task folder) matches the current task (older task versions
   are dropped), without "missing" and "infra"
   rows (those are not labels). Duplicate attempt ids count once.
2. Split: a fixed 20% of tasks is the test split, by a hash of the task id.
   Test tasks are never used to choose a set, only to check it.
3. Matrix: for each task t and configuration c, q[t][c] is the chance that
   one round of c (its K samples) solves t, from the measured attempts:
   the unbiased pass@K estimate 1 - C(n-a, K) / C(n, K) from n attempts with
   a accepted (when n < K: 1 - (1 - a/n)^K).
4. Greedy, cost aware: start with every task unsolved (u[t] = 1). Each step
   adds the configuration with the largest expected gain in "task solved
   within the set" per runner-second: sum of u[t] q[t][c] over the cost
   sum of u[t] K_c s_c, where s_c is c's measured runner-seconds per attempt.
   Then u[t] becomes u[t] (1 - q[t][c]). The gain is computed task by task
   on measured data, so tasks that every configuration fails stay unsolved
   and add nothing: there is no independence assumption across tasks or
   across configurations' overall rates. Within one task, different
   configurations' samples are separate draws, which is what the product
   per task assumes.
5. A candidate is only added when a bootstrap over TASKS puts the lower
   2.5% bound of its marginal gain above zero; otherwise the next best is
   tried. Stop at 8, or when no candidate passes.
6. Members are in the order they were added, which is conditional accepts
   per runner-second.
7. Checks: expected solved share and accepted tasks per runner-hour with
   bootstrap intervals on the selection tasks and on the test split, and a
   leave-one-family-out check (a set chosen without a family, scored on it).

Repair configurations only have data on tasks where an earlier round failed
to compile, so their q and cost are taken on those tasks only, and a repair
configuration is only added after at least one fresh one (a set that starts
with repair would have nothing to repair in its first round). Explored rows
need no reweighting here: every estimate is per (task, configuration) cell.
When intervals are wide the report says "not enough data" plainly.
"""
import argparse
import hashlib
import json
import random
import sys
import time
from math import comb
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.board.stats import wilson  # noqa: E402
from v3.rounds import configs as C  # noqa: E402
from v3.rounds.common import ROOT, TASK_TYPE, load_catalog  # noqa: E402
from v3.rounds.log import read_rows  # noqa: E402

SCHEMA = "v3-set-1"
MAX_SIZE = 8
TEST_PERCENT = 20
MIN_COVERAGE = 0.8
LOWER_Q = 0.025
MIN_TASKS = 10
WIDE = 0.30
NOT_LABELS = ("missing", "infra")


# ---------------------------------------------------------------- data

def is_test_task(task_id, percent=TEST_PERCENT):
    """The frozen test split: a fixed hash of the task id."""
    h = int(hashlib.sha256(f"v3-set-split:{task_id}".encode()).hexdigest()[:8], 16)
    return h % 100 < percent


def usable_rows(rows, task_type, catalog):
    """(rows, dropped counts). Current task hashes only, labels only, attempt ids once."""
    out, seen, dropped = [], set(), {}

    def drop(why):
        dropped[why] = dropped.get(why, 0) + 1

    for r in rows:
        if r.get("task_type") != task_type:
            drop("other task type")
            continue
        cat = catalog["tasks"].get(r.get("task_id"))
        if cat is None:
            drop("task not in catalog")
            continue
        if cat.get("eval_task_hash") and r.get("task_hash") != cat["eval_task_hash"]:
            drop("older task version")
            continue
        if r.get("status") in NOT_LABELS or not isinstance(r.get("accepted"), bool):
            drop("not a label (missing or infra)")
            continue
        if r.get("attempt_id") in seen:
            drop("duplicate attempt id")
            continue
        seen.add(r.get("attempt_id"))
        out.append(dict(r, task_family=cat.get("family")))
    return out, dropped


def pass_at_k(n, a, k):
    if n <= 0:
        return None
    if n >= k:
        return 1.0 - comb(n - a, k) / comb(n, k)
    return 1.0 - (1.0 - a / n) ** k


class Data:
    """Per (task, configuration) counts, per configuration cost and K."""

    def __init__(self, rows, library):
        self.cells = {}
        cost = {}
        self.unknown = set()
        for r in rows:
            cid = r.get("config_id")
            if cid not in library:
                self.unknown.add(cid)
                continue
            n, a = self.cells.get((r["task_id"], cid), (0, 0))
            self.cells[(r["task_id"], cid)] = (n + 1, a + int(r["accepted"]))
            sec = r.get("runner_seconds_share")
            if not isinstance(sec, (int, float)) or isinstance(sec, bool) or sec <= 0:
                sec = r.get("gen_seconds")
            if isinstance(sec, (int, float)) and not isinstance(sec, bool) and sec > 0:
                cost.setdefault(cid, []).append(float(sec))
        self.k = {cid: library[cid]["samples"] for cid in library}
        self.kind = {cid: library[cid]["kind"] for cid in library}
        self.sec = {cid: sum(v) / len(v) for cid, v in cost.items()}
        self.configs = sorted({cid for _, cid in self.cells if cid in self.sec})
        self.no_cost = sorted({cid for _, cid in self.cells} - set(self.sec))

    def q(self, task, cid):
        n, a = self.cells.get((task, cid), (0, 0))
        return pass_at_k(n, a, self.k[cid])

    def has(self, task, cid):
        return (task, cid) in self.cells

    def coverage(self, tasks, cid):
        return sum(self.has(t, cid) for t in tasks) / len(tasks) if tasks else 0.0


# ---------------------------------------------------------------- selection

def applies(data, task, cid):
    """Fresh configurations run on every task; repair ones only where they have data."""
    return data.kind[cid] == "fresh" or data.has(task, cid)


def step_numbers(data, tasks, u, cid):
    """(gain, cost) of adding cid: sums over tasks."""
    gain = cost = 0.0
    for t in tasks:
        if not applies(data, t, cid):
            continue
        gain += u[t] * (data.q(t, cid) or 0.0)
        cost += u[t] * data.k[cid] * data.sec[cid]
    return gain, cost


def quantile(values, q):
    s = sorted(values)
    if not s:
        return None
    i = min(len(s) - 1, max(0, int(round(q * (len(s) - 1)))))
    return s[i]


def boot_gain_low(data, tasks, u, cid, b, rng):
    vals = []
    for _ in range(b):
        sample = [tasks[rng.randrange(len(tasks))] for _ in tasks]
        g = sum(u[t] * (data.q(t, cid) or 0.0) for t in sample if applies(data, t, cid))
        vals.append(g / len(sample))
    return quantile(vals, LOWER_Q)


def eligible_configs(data, tasks):
    out = []
    for cid in data.configs:
        if data.kind[cid] == "repair":
            if any(data.has(t, cid) for t in tasks):
                out.append(cid)
        elif data.coverage(tasks, cid) >= MIN_COVERAGE:
            out.append(cid)
    return out


def greedy(data, tasks, b, rng, max_size=MAX_SIZE):
    """(members, steps, stop reason).

    Each step ranks the candidates by gain per runner-second and adds the
    first one whose bootstrap lower bound on the marginal gain is above zero.
    A candidate that fails the bound at one step is checked again at the next
    (its gain only shrinks, so it rarely comes back).
    """
    u = {t: 1.0 for t in tasks}
    members, steps = [], []
    candidates = eligible_configs(data, tasks)
    reason = "no configuration with data"
    while True:
        if len(members) >= max_size:
            reason = f"reached {max_size} members"
            break
        ranked = []
        has_fresh = any(data.kind[m] == "fresh" for m in members)
        for cid in candidates:
            if cid in members or (data.kind[cid] == "repair" and not has_fresh):
                continue
            gain, cost = step_numbers(data, tasks, u, cid)
            if gain > 0 and cost > 0:
                ranked.append((-gain / cost, cid, gain, cost))
        ranked.sort()
        if not ranked:
            reason = "no configuration adds solved tasks" if members else reason
            break
        chosen, failed = None, []
        for neg_rate, cid, gain, cost in ranked:
            low = boot_gain_low(data, tasks, u, cid, b, rng)
            if low is not None and low > 0:
                chosen = (cid, gain, cost, -neg_rate, low)
                break
            failed.append(cid)
        if chosen is None:
            reason = ("the bootstrap lower bound of every remaining configuration's marginal gain is at or "
                      f"below zero ({', '.join(failed)})")
            break
        cid, gain, cost, rate, low = chosen
        members.append(cid)
        steps.append({"config": cid, "gain_tasks": round(gain, 4), "gain_share": round(gain / len(tasks), 4),
                      "gain_share_low": round(low, 4), "cost_s": round(cost, 1),
                      "accepts_per_runner_hour": round(rate * 3600, 3), "passed_over": failed})
        for t in tasks:
            if applies(data, t, cid):
                u[t] *= 1.0 - (data.q(t, cid) or 0.0)
    return members, steps, reason


def walk(data, tasks, members):
    """(expected solved tasks, expected runner-seconds) of walking down members on tasks."""
    solved = secs = 0.0
    for t in tasks:
        u = 1.0
        for cid in members:
            if not applies(data, t, cid):
                continue
            secs += u * data.k[cid] * data.sec[cid]
            u *= 1.0 - (data.q(t, cid) or 0.0)
        solved += 1.0 - u
    return solved, secs


def expected(data, tasks, members, b, rng):
    tasks = [t for t in tasks if any(data.has(t, c) for c in members)] if members else []
    if not tasks or not members:
        return {"tasks": len(tasks), "solved_share": None, "solved_share_interval": None,
                "accepted_per_runner_hour": None, "accepted_per_runner_hour_interval": None}
    solved, secs = walk(data, tasks, members)
    shares, rates = [], []
    for _ in range(b):
        sample = [tasks[rng.randrange(len(tasks))] for _ in tasks]
        s, c = walk(data, sample, members)
        shares.append(s / len(sample))
        if c > 0:
            rates.append(s / c * 3600)

    def r4(v):
        return round(v, 4) if v is not None else None
    return {"tasks": len(tasks), "solved_share": r4(solved / len(tasks)),
            "solved_share_interval": [r4(quantile(shares, LOWER_Q)), r4(quantile(shares, 1 - LOWER_Q))],
            "accepted_per_runner_hour": r4(solved / secs * 3600) if secs else None,
            "accepted_per_runner_hour_interval": [r4(quantile(rates, LOWER_Q)), r4(quantile(rates, 1 - LOWER_Q))]
            if rates else None}


def enough(exp_sel, n_sel):
    notes = []
    if n_sel < MIN_TASKS:
        notes.append(f"not enough data: {n_sel} selection tasks (want {MIN_TASKS} or more)")
    iv = exp_sel.get("solved_share_interval")
    if iv and iv[0] is not None and iv[1] - iv[0] > WIDE:
        notes.append(f"not enough data: the solved-share interval is {iv[1] - iv[0]:.2f} wide")
    return not notes, notes


def build_group(data, sel_tasks, test_tasks, b, seed):
    rng = random.Random(seed)
    members, steps, reason = greedy(data, sel_tasks, b, rng)
    exp_sel = expected(data, sel_tasks, members, b, rng)
    exp_test = expected(data, test_tasks, members, b, rng)
    ok, notes = enough(exp_sel, len(sel_tasks))
    if not members:
        ok = False
        notes.append("not enough data: no configuration could be chosen")
    return {"configs": members, "steps": steps, "stop": reason, "selection_tasks": len(sel_tasks),
            "test_tasks": len(test_tasks), "expected": exp_sel, "test": exp_test, "enough_data": ok,
            "notes": notes}


def lofo(data, sel_by_family, all_set, b, seed):
    """Leave one family out: a set chosen without family F, scored on F, next to the full set."""
    out = {}
    for fam, tasks in sorted(sel_by_family.items()):
        others = [t for f, ts in sel_by_family.items() if f != fam for t in ts]
        rng = random.Random(seed)
        members, _, _ = greedy(data, others, b, rng)
        without = expected(data, tasks, members, b, rng)
        with_all = expected(data, tasks, all_set, b, rng)
        out[fam] = {"tasks": len(tasks), "set_without_family": members,
                    "solved_share_without": without["solved_share"],
                    "solved_share_with_full_set": with_all["solved_share"]}
    return out


def build(rows, task_type=TASK_TYPE, library=None, catalog=None, b=1000, seed=1, previous=None):
    catalog = catalog or load_catalog()
    library = C.load_all() if library is None else library
    used, dropped = usable_rows(rows, task_type, catalog)
    data = Data(used, library)
    tasks = sorted({r["task_id"] for r in used})
    family = {t: catalog["tasks"][t]["family"] for t in tasks}
    test = [t for t in tasks if is_test_task(t)]
    sel = [t for t in tasks if not is_test_task(t)]
    sel_by_family, test_by_family = {}, {}
    for t in sel:
        sel_by_family.setdefault(family[t], []).append(t)
    for t in test:
        test_by_family.setdefault(family[t], []).append(t)
    sets = {"_all": build_group(data, sel, test, b, seed)}
    for fam in sorted(set(sel_by_family) | set(test_by_family)):
        sets[fam] = build_group(data, sel_by_family.get(fam, []), test_by_family.get(fam, []), b, seed)
    per_config = {}
    for (t, cid), (n, a) in sorted(data.cells.items()):
        acc = per_config.setdefault(cid, [0, 0, 0])
        acc[0] += n
        acc[1] += a
        acc[2] += 1
    config_summary = {}
    for cid, (n, a, ntasks) in sorted(per_config.items()):
        lo, hi = wilson(a, n)
        config_summary[cid] = {"attempts": n, "accepted": a, "tasks": ntasks, "accept_rate": round(a / n, 4),
                               "interval": [round(lo, 4), round(hi, 4)], "kind": data.kind[cid],
                               "samples_k": data.k[cid],
                               "runner_s_per_attempt": round(data.sec[cid], 3) if cid in data.sec else None}
    stamps = sorted(r["timestamp"] for r in used if isinstance(r.get("timestamp"), str))
    version = (previous or {}).get("version", 0) + 1 if isinstance((previous or {}).get("version"), int) else 1
    return {
        "schema": SCHEMA, "task_type": task_type, "version": version,
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "data_window": {"first": stamps[0] if stamps else None, "last": stamps[-1] if stamps else None,
                        "runs": sorted({str(r["run_id"]) for r in used}), "rows_read": len(rows),
                        "rows_used": len(used), "dropped": dropped, "tasks": len(tasks),
                        "configs_with_data": data.configs, "configs_not_in_library": sorted(x for x in data.unknown if x),
                        "configs_without_cost": data.no_cost,
                        "evaluator_hashes": sorted({r["evaluator_hash"] for r in used if r.get("evaluator_hash")}),
                        "suite_hashes": sorted({r["suite_hash"] for r in used if r.get("suite_hash")})},
        "stop_rule": {"max_size": MAX_SIZE, "bootstrap_over": "tasks", "bootstrap": b, "seed": seed,
                      "rule": f"add the best gain per runner-second while the {LOWER_Q:.1%} bootstrap bound of "
                              "its marginal gain is above zero", "min_coverage_fresh": MIN_COVERAGE},
        "split": {"method": f"sha256('v3-set-split:' + task id), first 8 hex digits mod 100 < {TEST_PERCENT}",
                  "test_tasks": test},
        "configurations": config_summary,
        "sets": sets,
        "leave_one_family_out": lofo(data, sel_by_family, sets["_all"]["configs"], b, seed),
    }


# ---------------------------------------------------------------- report

def _f(v, pct=False):
    if v is None:
        return "n/a"
    return f"{v * 100:.0f}%" if pct else f"{v:g}"


def _iv(iv, pct=False):
    if not iv or iv[0] is None:
        return "n/a"
    return f"{_f(iv[0], pct)} to {_f(iv[1], pct)}"


def render_md(doc):
    dw = doc["data_window"]
    out = [f"# Sets for {doc['task_type']}, version {doc['version']}", "",
           f"Built {doc['built_at']} from {dw['rows_used']} attempts ({dw['rows_read']} read) on {dw['tasks']} tasks, "
           f"runs {', '.join(dw['runs']) or 'none'}, from {dw['first'] or 'n/a'} to {dw['last'] or 'n/a'}.", "",
           f"Dropped: {json.dumps(dw['dropped'], sort_keys=True)}. Configurations with data: "
           f"{', '.join(dw['configs_with_data']) or 'none'}.", ""]
    if dw["configs_not_in_library"]:
        out += [f"Rows from configurations not in v3/configs (not usable in a set): "
                f"{', '.join(dw['configs_not_in_library'])}.", ""]
    out += [f"Stop rule: {doc['stop_rule']['rule']}; at most {doc['stop_rule']['max_size']} members. "
            f"Test split: {len(doc['split']['test_tasks'])} tasks, never used to choose.", ""]
    out += ["## Configurations (all tasks with data)", "",
            "| configuration | kind | K | tasks | attempts | accepted | accept rate (95% Wilson) | runner s per attempt |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for cid, c in doc["configurations"].items():
        out.append(f"| {cid} | {c['kind']} | {c['samples_k']} | {c['tasks']} | {c['attempts']} | {c['accepted']} | "
                   f"{_f(c['accept_rate'], True)} ({_iv(c['interval'], True)}) | {_f(c['runner_s_per_attempt'])} |")
    out.append("")
    for name, s in doc["sets"].items():
        title = "All families" if name == "_all" else f"Family {name}"
        out += [f"## {title}", ""]
        if not s["enough_data"]:
            out += [f"**{n[0].upper() + n[1:]}.**" for n in s["notes"]] + [""]
        out += [f"Set: {', '.join(s['configs']) or '(empty)'}. Stopped because: {s['stop']}.", ""]
        if s["steps"]:
            out += ["| step | configuration | gain (share of tasks) | lower bound | accepts per runner-hour |",
                    "| --- | --- | --- | --- | --- |"]
            for i, st in enumerate(s["steps"], 1):
                out.append(f"| {i} | {st['config']} | {_f(st['gain_share'], True)} | {_f(st['gain_share_low'], True)} "
                           f"| {_f(st['accepts_per_runner_hour'])} |")
            out.append("")
        for label, e in (("selection tasks", s["expected"]), ("test split", s["test"])):
            out.append(f"- {label} ({e['tasks']}): solved {_f(e['solved_share'], True)} "
                       f"({_iv(e['solved_share_interval'], True)}), accepted tasks per runner-hour "
                       f"{_f(e['accepted_per_runner_hour'])} ({_iv(e['accepted_per_runner_hour_interval'])})")
        out.append("")
    out += ["## Leave one family out", "",
            "A set chosen without the family, scored on the family, next to the full set.", "",
            "| family | tasks | solved without it | solved with the full set |", "| --- | --- | --- | --- |"]
    for fam, r in doc["leave_one_family_out"].items():
        out.append(f"| {fam} | {r['tasks']} | {_f(r['solved_share_without'], True)} | "
                   f"{_f(r['solved_share_with_full_set'], True)} |")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--log", nargs="+", type=Path, default=[ROOT / "results" / "v3" / "log"])
    ap.add_argument("--task-type", default=TASK_TYPE)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--report", type=Path, default=None)
    ap.add_argument("--bootstrap", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args(argv)
    out = args.out or ROOT / "v3" / "sets" / f"{args.task_type}.json"
    report = args.report or out.with_suffix(".md")
    previous = None
    if out.is_file():
        try:
            previous = json.loads(out.read_text())
        except ValueError:
            previous = None
    doc = build(read_rows(args.log), args.task_type, b=args.bootstrap, seed=args.seed, previous=previous)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    report.write_text(render_md(doc))
    print(json.dumps({"version": doc["version"], "all": doc["sets"]["_all"]["configs"],
                      "enough_data": doc["sets"]["_all"]["enough_data"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
