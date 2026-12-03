"""The set builder on synthetic log rows."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from v3.rounds import configs as C
from v3.rounds import planner as PL
from v3.rounds.common import load_catalog
from v3.rounds.log import write_rows
from v3.sets import build_sets as B

CATALOG = load_catalog()
TASKS = sorted(CATALOG["tasks"])
LIB = C.load_all()
SEL = [t for t in TASKS if not B.is_test_task(t)]
TEST = [t for t in TASKS if B.is_test_task(t)]


def rows_for(cid, task, n, accepted, sec=1.0, run="1", status=None, task_hash=None):
    out = []
    for i in range(n):
        ok = i < accepted
        out.append({"schema": "v3-attempt-1", "attempt_id": f"{run}:{cid}:{task}:{i}", "run_id": run,
                    "timestamp": "2026-12-02T10:00:00Z", "task_id": task, "task_type": "write-function",
                    "task_hash": task_hash or CATALOG["tasks"][task]["eval_task_hash"], "config_id": cid,
                    "accepted": ok, "status": status or ("pass" if ok else "wrong_answer"),
                    "runner_seconds_share": sec, "gen_seconds": sec, "evaluator_hash": "e" * 64,
                    "suite_hash": CATALOG["suite_hash"]})
    return out


def scenario(extra=None):
    """e2b (cheap) and 4b solve the same tasks A; 9b alone solves B; nobody solves the rest."""
    a, b = set(SEL[:12]) | set(TEST[:2]), set(SEL[12:20]) | set(TEST[2:3])
    rows = []
    for t in TASKS:
        rows += rows_for("gemma4-e2b-fresh", t, 8, 8 if t in a else 0, sec=0.5)
        rows += rows_for("qwen35-4b-fresh", t, 8, 8 if t in a else 0, sec=1.0)
        rows += rows_for("qwen35-9b-fresh", t, 8, 8 if t in b else 0, sec=3.0)
    return rows + (extra or []), a, b


class Units(unittest.TestCase):
    def test_pass_at_k(self):
        self.assertEqual(B.pass_at_k(8, 0, 4), 0.0)
        self.assertEqual(B.pass_at_k(8, 8, 4), 1.0)
        self.assertAlmostEqual(B.pass_at_k(4, 1, 4), 1.0)
        self.assertAlmostEqual(B.pass_at_k(8, 1, 4), 0.5)
        self.assertAlmostEqual(B.pass_at_k(2, 1, 4), 1 - 0.5 ** 4)
        self.assertIsNone(B.pass_at_k(0, 0, 4))

    def test_split_is_fixed_and_about_a_fifth(self):
        self.assertEqual([B.is_test_task(t) for t in TASKS], [B.is_test_task(t) for t in TASKS])
        self.assertTrue(0.05 < len(TEST) / len(TASKS) < 0.40, len(TEST))
        self.assertTrue(TEST and SEL)

    def test_usable_rows(self):
        t = TASKS[0]
        rows = (rows_for("qwen35-4b-fresh", t, 2, 1) + rows_for("qwen35-4b-fresh", t, 2, 1)  # duplicates
                + rows_for("qwen35-4b-fresh", t, 1, 0, run="2", status="infra")
                + rows_for("qwen35-4b-fresh", t, 1, 0, run="3", task_hash="0" * 64)
                + [dict(rows_for("qwen35-4b-fresh", t, 1, 0, run="4")[0], task_type="kill-mutant")])
        used, dropped = B.usable_rows(rows, "write-function", CATALOG)
        self.assertEqual(len(used), 2)
        self.assertEqual(dropped, {"duplicate attempt id": 2, "not a label (missing or infra)": 1,
                                   "older task version": 1, "other task type": 1})


class Selection(unittest.TestCase):
    def test_coverage_not_vote(self):
        rows, a, b = scenario()
        doc = B.build(rows, library=LIB, catalog=CATALOG, b=300)
        s = doc["sets"]["_all"]
        # e2b first (cheapest per accept), then 9b; 4b fails on exactly the same tasks as e2b, so it adds nothing.
        self.assertEqual(s["configs"], ["gemma4-e2b-fresh", "qwen35-9b-fresh"])
        self.assertNotIn("qwen35-4b-fresh", s["configs"])
        sel_solvable = len([t for t in SEL if t in a | b])
        self.assertAlmostEqual(s["expected"]["solved_share"], round(sel_solvable / len(SEL), 4))
        e = s["expected"]
        self.assertLessEqual(e["solved_share_interval"][0], e["solved_share"])
        self.assertGreaterEqual(e["solved_share_interval"][1], e["solved_share"])
        self.assertGreater(e["accepted_per_runner_hour"], 0)
        self.assertEqual(s["test"]["tasks"], len(TEST))

    def test_rare_gain_stops_on_the_bootstrap_bound(self):
        rows, a, b = scenario()
        lone = [t for t in SEL if t not in a | b][0]
        rows += [r for t in TASKS for r in rows_for("qwen3-8b-fresh", t, 8, 8 if t == lone else 0, sec=0.1)]
        s = B.build(rows, library=LIB, catalog=CATALOG, b=500)["sets"]["_all"]
        self.assertNotIn("qwen3-8b-fresh", s["configs"])
        # It is passed over, and the real gain behind it is still taken.
        self.assertEqual(s["configs"], ["gemma4-e2b-fresh", "qwen35-9b-fresh"])
        self.assertIn("qwen3-8b-fresh", s["steps"][1]["passed_over"])
        self.assertIn("bootstrap lower bound", s["stop"])

    def test_test_split_never_chooses(self):
        rows, a, b = scenario()
        base = B.build(rows, library=LIB, catalog=CATALOG, b=200)["sets"]["_all"]["configs"]
        # A configuration that is perfect on the test tasks only.
        rows += [r for t in TASKS for r in rows_for("granite-4-2-8b-fresh", t, 8, 8 if t in TEST else 0, sec=0.1)]
        doc = B.build(rows, library=LIB, catalog=CATALOG, b=200)
        self.assertEqual(doc["sets"]["_all"]["configs"], base)
        self.assertEqual(doc["split"]["test_tasks"], TEST)

    def test_at_most_eight(self):
        rows = []
        cfgs = [c for c in sorted(LIB) if LIB[c]["kind"] == "fresh"]
        for i, cid in enumerate(cfgs):
            for j, t in enumerate(TASKS):
                rows += rows_for(cid, t, 4, 4 if j % len(cfgs) == i or j % 3 == i % 3 else 0, sec=1.0 + i)
        s = B.build(rows, library=LIB, catalog=CATALOG, b=200)["sets"]["_all"]
        self.assertLessEqual(len(s["configs"]), B.MAX_SIZE)
        self.assertEqual(len(set(s["configs"])), len(s["configs"]))

    def test_repair_config_counts_only_where_it_ran(self):
        rows, a, b = scenario()
        rest = [t for t in SEL if t not in a | b]
        rows += [r for t in rest for r in rows_for("qwen35-9b-repair", t, 4, 4, sec=2.0)]
        s = B.build(rows, library=LIB, catalog=CATALOG, b=200)["sets"]["_all"]
        self.assertIn("qwen35-9b-repair", s["configs"])

    def test_repair_never_comes_first(self):
        rows = [r for t in SEL[:12] for r in rows_for("qwen35-9b-repair", t, 4, 4, sec=0.1)]
        rows += [r for t in TASKS for r in rows_for("qwen35-4b-fresh", t, 8, 8 if t in SEL[12:20] else 0)]
        s = B.build(rows, library=LIB, catalog=CATALOG, b=200)["sets"]["_all"]
        self.assertEqual(s["configs"], ["qwen35-4b-fresh", "qwen35-9b-repair"])

    def test_small_families_say_not_enough_data(self):
        # The real families are all large now, so build a catalog with two
        # families too small to choose from (fewer than MIN_TASKS selection
        # tasks each) next to one that is big enough.
        small_a, small_b = SEL[:3], SEL[3:7]
        family = {t: "tiny-a" if t in small_a else "tiny-b" if t in small_b else "big" for t in TASKS}
        catalog = dict(CATALOG, tasks={t: dict(v, family=family[t]) for t, v in CATALOG["tasks"].items()})
        rows, _, _ = scenario()
        doc = B.build(rows, library=LIB, catalog=catalog, b=100)
        fams = sorted(k for k in doc["sets"] if k != "_all")
        self.assertEqual(fams, ["big", "tiny-a", "tiny-b"])
        self.assertFalse(doc["sets"]["tiny-a"]["enough_data"])
        self.assertFalse(doc["sets"]["tiny-b"]["enough_data"])
        self.assertTrue(doc["sets"]["big"]["enough_data"])
        md = B.render_md(doc)
        self.assertIn("Not enough data", md)
        self.assertIn("Leave one family out", md)
        self.assertEqual(set(doc["leave_one_family_out"]), {family[t] for t in SEL})

    def test_no_rows(self):
        doc = B.build([], library=LIB, catalog=CATALOG, b=10)
        self.assertEqual(doc["sets"]["_all"]["configs"], [])
        self.assertFalse(doc["sets"]["_all"]["enough_data"])


class Cli(unittest.TestCase):
    def test_files_version_and_planner(self):
        rows, _, _ = scenario()
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "log"
            write_rows(log / "attempts-1.jsonl", rows)
            out = Path(tmp) / "sets" / "write-function.json"
            for want in (1, 2):
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(B.main(["--log", str(log), "--out", str(out), "--bootstrap", "100"]), 0)
                doc = json.loads(out.read_text())
                self.assertEqual(doc["version"], want)
            self.assertTrue(out.with_suffix(".md").is_file())
            self.assertEqual(doc["data_window"]["runs"], ["1"])
            run = PL.plan_run("write-function", "", "all", 6, 0.0, sets_dir=out.parent)
            self.assertEqual([p["config"] for p in run["picks"]], doc["sets"]["_all"]["configs"])
            self.assertEqual(run["set_version"], 2)


if __name__ == "__main__":
    unittest.main()
