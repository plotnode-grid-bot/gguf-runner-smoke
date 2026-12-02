import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

import campaign
import grade_rust
import metrics
import rank
import roster

REPO = Path(__file__).resolve().parent.parent
SIGNAL_TIME = "\tCommand terminated by signal 9\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 0:07.69\n\tExit status: 0\n"


class InfraDetect(unittest.TestCase):
    def test_signal(self):
        self.assertEqual(metrics.parse_signal(SIGNAL_TIME), 9)
        self.assertEqual(metrics.infra_failure(SIGNAL_TIME, "0\n", "partial text"), "signal 9")
        self.assertEqual(metrics.parse_gnu_time(SIGNAL_TIME)["term_signal"], 9)

    def test_nonzero_exit_with_empty_completion(self):
        self.assertIn("exit 137", metrics.infra_failure("", "137\n", "  \n"))
        self.assertIsNone(metrics.infra_failure("", "137\n", "some code"))
        self.assertIsNone(metrics.infra_failure("", "0\n", ""))
        self.assertIsNone(metrics.infra_failure("", "", ""))
        self.assertIsNone(metrics.infra_failure("", "junk", ""))


class GradeRustInfra(unittest.TestCase):
    def grade(self, timed, exit_text, completion):
        catalog = json.loads((REPO / "tasks" / "rust" / "catalog.json").read_text())
        task = catalog[0]
        os.environ["ARENA_SUITE"] = "rust"
        self.addCleanup(os.environ.pop, "ARENA_SUITE", None)
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        out = Path(d)
        (out / "exit.txt").write_text(exit_text)
        code = f"pub fn {task['entry']}() {{}}\n"
        return grade_rust.grade_text(REPO, "m", task["id"], completion, timed, "", out, code=code)

    def test_signal_is_infra_not_no_code(self):
        g = self.grade(SIGNAL_TIME, "0\n", "")
        self.assertEqual(g["error"], "infra")
        self.assertFalse(g["passed"])

    def test_nonzero_empty_is_infra(self):
        g = self.grade("", "1\n", "")
        self.assertEqual(g["error"], "infra")

    def test_empty_completion_with_clean_exit_is_still_no_code(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        os.environ["ARENA_SUITE"] = "rust"
        self.addCleanup(os.environ.pop, "ARENA_SUITE", None)
        catalog = json.loads((REPO / "tasks" / "rust" / "catalog.json").read_text())
        (Path(d) / "exit.txt").write_text("0\n")
        g = grade_rust.grade_text(REPO, "m", catalog[0]["id"], "", "", "", Path(d))
        self.assertEqual(g["error"], "no-code")


def cell(model, task, passed, error=None, run=5, ok=None):
    return {"id": model, "task": task, "passed": passed, "error": error,
            "tests_run": run, "tests_passed": run if passed else 0}


def collect(root, cells):
    for c in cells:
        d = root / c["id"] / c["task"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "grade.json").write_text(json.dumps(c))
    return root


class RankIncomplete(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def rows(self):
        collect(self.tmp, [
            cell("good", "a", True), cell("good", "b", False, "fail"),
            cell("hurt", "a", True), cell("hurt", "b", False, "infra", 0),
            cell("short", "a", True),
        ])
        return rank.load_rows(self.tmp, ["a", "b"])

    def test_flags(self):
        by = {r["id"]: r for r in self.rows()}
        self.assertFalse(by["good"]["incomplete"])
        self.assertEqual(by["hurt"]["infra_tasks"], ["b"])
        self.assertEqual(by["short"]["missing_tasks"], ["b"])
        self.assertTrue(by["short"]["incomplete"])
        self.assertEqual(by["short"]["tasks_total"], 2)

    def test_markdown_has_separate_section(self):
        ranked, incomplete = rank.split_rows(self.rows())
        self.assertEqual([r["id"] for r in ranked], ["good"])
        text = rank.markdown(ranked, {"suite_name": "rust"}, incomplete)
        head, tail = text.split("## Incomplete, not ranked")
        self.assertNotIn("hurt", head.split("## Per task")[0])
        self.assertIn("hurt", tail)
        self.assertIn("short", tail)

    def test_nobody_complete(self):
        text = rank.markdown([], {"suite_name": "rust"}, [{"id": "x", "infra_tasks": ["a"], "missing_tasks": [], "tasks_passed": 0, "tasks_total": 1}])
        self.assertIn("nothing is ranked", text)

    def test_metrics_rows_carry_hit_cap_and_exit_status(self):
        c = cell("good", "a", True)
        c.update({"hit_cap": True, "exit_status": 0})
        collect(self.tmp, [c])
        task = rank.load_rows(self.tmp)[0]["tasks"]["a"]
        self.assertTrue(task["hit_cap"])
        self.assertEqual(task["exit_status"], 0)


class NoDecision(unittest.TestCase):
    def test_roster_incomplete_is_no_decision(self):
        strong = {"tasks_passed": 5, "tests_passed": 50, "gen_tps": 1}
        weak = {"tasks_passed": 0, "tests_passed": 0, "gen_tps": 1}
        d = roster.decision(dict(strong, incomplete=True), weak)
        self.assertEqual((d["accept"], d["no_decision"]), (False, True))
        d = roster.decision(strong, dict(weak, incomplete=True))
        self.assertTrue(d["no_decision"])
        d = roster.decision(weak, strong)
        self.assertEqual((d["accept"], d["no_decision"]), (False, False))
        self.assertTrue(roster.decision(strong, weak)["accept"])
        self.assertEqual(roster.better(dict(strong, incomplete=True), weak)[0], True)  # old helper unchanged

    def test_campaign_judge_infra_challenger(self):
        import test_campaign as tc
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            tc.build(root)
            os.environ["GITHUB_RUN_ID"] = "run-infra"
            self.addCleanup(os.environ.pop, "GITHUB_RUN_ID", None)
            collected = tc.write_collected(root / "col", "challenger", "only", True, 5, 9)
            g = collected / "challenger" / "only" / "grade.json"
            data = json.loads(g.read_text())
            data.update({"passed": False, "tests_passed": 0, "tests_run": 0, "error": "infra"})
            g.write_text(json.dumps(data))
            before = (root / "models.json").read_text()
            decision = campaign.judge(root, "rust", "weak", "challenger", collected)
            self.assertFalse(decision["accept"])
            self.assertTrue(decision["no_decision"])
            self.assertEqual((root / "models.json").read_text(), before)


if __name__ == "__main__":
    unittest.main()
