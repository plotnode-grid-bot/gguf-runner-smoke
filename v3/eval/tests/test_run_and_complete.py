import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from v3.eval import complete, run_eval
from v3.eval.evaluate import load_tasks
from v3.eval.tests.fixture import TASKKIT, TASKS, have_cargo, record

TASK = load_tasks(TASKS)["clamp_add"]


def fake_grade(model, sample, status="wrong_answer", ev="a" * 64):
    return {
        "schema": "v3-grade-1",
        "candidate": {"model": model, "task": "clamp_add", "sample_id": sample, "protocol": "t",
                      "run_id": None, "raw_sha256": "b" * 64},
        "task_version": TASK.version, "task_hash": TASK.hash, "evaluator_hash": ev,
        "status": status, "detail": None, "stages": [{"name": "validate", "ok": True}],
        "sources": {"extracted": None, "fixed": None}, "rustc_codes": [], "diagnostics": None,
        "seed": 1, "cases": 1, "timing": {},
    }


def write(base: Path, grade, path=None):
    c = grade["candidate"]
    path = path or base / c["model"] / c["task"] / f"{c['sample_id']}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(grade))


class Complete(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.tasks = load_tasks(TASKS)
        self.cells = {(m, "clamp_add", s) for m in ("m1", "m2") for s in ("s1", "s2")}

    def tearDown(self):
        self.tmp.cleanup()

    def fill(self):
        for m, _, s in self.cells:
            write(self.dir, fake_grade(m, s))

    def test_all_present(self):
        self.fill()
        r = complete.check(self.cells, self.dir, self.tasks)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["complete_models"], ["m1", "m2"])

    def test_missing_cell_marks_only_that_model(self):
        self.fill()
        (self.dir / "m2" / "clamp_add" / "s2.json").unlink()
        r = complete.check(self.cells, self.dir, self.tasks)
        self.assertFalse(r["ok"])
        self.assertEqual(r["complete_models"], ["m1"])
        self.assertIn("m2", r["incomplete_models"])

    def test_infra_is_incomplete(self):
        self.fill()
        write(self.dir, fake_grade("m1", "s1", status="infra"))
        r = complete.check(self.cells, self.dir, self.tasks)
        self.assertEqual(r["complete_models"], ["m2"])

    def test_mixed_evaluator_hash_fails_everyone(self):
        self.fill()
        write(self.dir, fake_grade("m1", "s1", ev="c" * 64))
        r = complete.check(self.cells, self.dir, self.tasks)
        self.assertEqual(r["complete_models"], [])
        self.assertTrue(r["errors"])

    def test_expected_hash_mismatch(self):
        self.fill()
        r = complete.check(self.cells, self.dir, self.tasks, want_hash="d" * 64)
        self.assertEqual(r["complete_models"], [])

    def test_identity_must_match_path(self):
        self.fill()
        g = fake_grade("m1", "s2")
        write(self.dir, g, self.dir / "m1" / "clamp_add" / "s1.json")
        r = complete.check(self.cells, self.dir, self.tasks)
        self.assertNotIn("m1", r["complete_models"])

    def test_task_hash_mismatch(self):
        self.fill()
        g = fake_grade("m1", "s1")
        g["task_hash"] = "e" * 64
        write(self.dir, g)
        self.assertNotIn("m1", complete.check(self.cells, self.dir, self.tasks)["complete_models"])

    def test_unknown_model_task_and_stray(self):
        self.fill()
        write(self.dir, fake_grade("m9", "s1"))
        g = fake_grade("m1", "s1")
        g["candidate"]["task"] = "other"
        write(self.dir, g)
        (self.dir / "stray.txt").write_text("x")
        r = complete.check(self.cells, self.dir, self.tasks)
        self.assertFalse(r["ok"])
        self.assertEqual(len(r["errors"]), 3, r["errors"])
        self.assertNotIn("m1", r["complete_models"])

    def test_invalid_grade(self):
        self.fill()
        g = fake_grade("m1", "s1", status="pass")  # pass without run stages is invalid
        write(self.dir, g)
        self.assertNotIn("m1", complete.check(self.cells, self.dir, self.tasks)["complete_models"])


@unittest.skipUnless(have_cargo(), "cargo not installed")
class RunEvalLocal(unittest.TestCase):
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            cands = tmp / "cands"
            cands.mkdir()
            for name, sample in (("good", "s1"), ("compile_error", "s2")):
                (cands / f"{name}.json").write_text(json.dumps(record(name, sample=sample)))
            dup = record("good", sample="s3")
            (cands / "dup_a.json").write_text(json.dumps(dup))
            (cands / "dup_b.json").write_text(json.dumps(dup))
            (cands / "junk.json").write_text("{not json")
            out = tmp / "out"
            quiet = redirect_stdout(io.StringIO())
            quiet.__enter__()
            self.addCleanup(quiet.__exit__, None, None, None)
            rc = run_eval.main(["--candidates", str(cands), "--tasks", str(TASKS), "--out", str(out),
                                "--sandbox", "local", "--seed", "3", "--cases", "20", "--jobs", "2",
                                "--taskkit", str(TASKKIT)])
            self.assertEqual(rc, 0)
            manifest = json.loads((out / "evaluation.json").read_text())
            self.assertEqual(manifest["counts"], {"compile_error": 1, "infra": 1, "pass": 1})
            self.assertEqual(len(manifest["rejected"]), 3)
            self.assertTrue(manifest["toolchain"]["cargo"].startswith("cargo "))
            spec = tmp / "expected.json"
            spec.write_text(json.dumps({"models": ["fixture-model"], "tasks": ["clamp_add"],
                                        "samples": ["s1", "s2"]}))
            rc = complete.main(["--expected", str(spec), "--grades", str(out / "grades"), "--tasks", str(TASKS),
                                "--evaluator-hash", manifest["evaluator_hash"], "--out", str(tmp / "c.json")])
            report = json.loads((tmp / "c.json").read_text())
            # s3 (the duplicate) is an infra grade that was not expected: the model is incomplete.
            self.assertEqual(rc, 1)
            self.assertEqual(report["complete_models"], [])
            (out / "grades" / "fixture-model" / "clamp_add" / "s3.json").unlink()
            self.assertEqual(complete.main(["--expected", str(spec), "--grades", str(out / "grades"),
                                            "--tasks", str(TASKS)]), 0)
            with self.assertRaises(SystemExit):
                run_eval.main(["--candidates", str(cands), "--tasks", str(TASKS), "--out", str(out),
                               "--sandbox", "local", "--seed", "3", "--taskkit", str(TASKKIT)])


if __name__ == "__main__":
    unittest.main()
