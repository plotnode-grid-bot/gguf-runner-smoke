import json
import tempfile
import unittest
from pathlib import Path

import materialize as mz

TASKS = Path(__file__).resolve().parent.parent / "tasks"


class StubTests(unittest.TestCase):
    def stub_body(self, ret):
        task = {"signature": f"pub fn f(a: u32, b: &[(u32, u32)]) -> {ret}"}
        return mz.stub_source(task)

    def test_default_types(self):
        for ret in ("Option<(u32, u32)>", "Vec<(i32, i32)>", "String", "bool", "u64",
                    "Option<std::cmp::Ordering>", "(u8, Vec<u8>)"):
            self.assertIn("Default::default()", self.stub_body(ret), ret)

    def test_result_types(self):
        self.assertIn("Ok(Default::default())", self.stub_body("Result<u32, ()>"))
        self.assertIn("Ok(Default::default())", self.stub_body("Result<(Vec<u8>, Vec<u8>), usize>"))

    def test_result_with_non_default_ok(self):
        self.assertIn("Err(Default::default())", self.stub_body("Result<std::cmp::Ordering, u8>"))

    def test_unknown_type_raises(self):
        with self.assertRaises(ValueError):
            self.stub_body("std::cmp::Ordering")

    def test_no_return_type(self):
        self.assertIn("Default::default()", mz.stub_source({"signature": "pub fn f(x: u8)"}))

    def test_every_task_has_a_stub(self):
        for d in TASKS.iterdir():
            if (d / "task.json").is_file():
                src = mz.stub_source(mz.load_task(d))
                self.assertIn(mz.load_task(d)["signature"], src)


class LoadTaskTests(unittest.TestCase):
    def write(self, tmp, data):
        Path(tmp, "task.json").write_text(json.dumps(data))

    def good(self):
        return {"id": "t", "entry": "t", "signature": "pub fn t() -> u8", "family": "x",
                "version": 1, "cases": 10, "case_timeout_ms": 5}

    def test_good(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.write(tmp, self.good())
            self.assertEqual(mz.load_task(tmp)["id"], "t")

    def test_missing_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = self.good()
            del d["cases"]
            self.write(tmp, d)
            with self.assertRaises(ValueError):
                mz.load_task(tmp)

    def test_bad_id_and_negative_cases(self):
        for key, val in (("id", "../x"), ("cases", -1), ("cases", True)):
            with tempfile.TemporaryDirectory() as tmp:
                d = self.good()
                d[key] = val
                self.write(tmp, d)
                with self.assertRaises(ValueError):
                    mz.load_task(tmp)


class WorkspaceTests(unittest.TestCase):
    task = TASKS / "accept_if_current"

    def test_candidate_workspace_has_no_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            mz.materialize_candidate(self.task, b"// candidate\n", tmp)
            files = {p.relative_to(tmp).as_posix() for p in Path(tmp).rglob("*") if p.is_file()}
            self.assertIn("candidate/src/lib.rs", files)
            self.assertIn("runner/src/driver.rs", files)
            self.assertFalse(any("reference" in f or "judge" in f for f in files), files)
            ref = (self.task / "reference.rs").read_text()
            for f in files:
                self.assertNotIn(ref, Path(tmp, f).read_text(errors="replace"))
            self.assertEqual(Path(tmp, "candidate/src/lib.rs").read_bytes(), b"// candidate\n")
            self.assertIn('unsafe_code = "forbid"', Path(tmp, "candidate/Cargo.toml").read_text())

    def test_judge_workspace_has_no_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            mz.materialize_judge(self.task, tmp)
            files = {p.relative_to(tmp).as_posix() for p in Path(tmp).rglob("*") if p.is_file()}
            self.assertIn("reference/src/lib.rs", files)
            self.assertIn("judge/src/task_meta.rs", files)
            self.assertFalse(any("candidate" in f or "runner" in f for f in files), files)
            toml = Path(tmp, "Cargo.toml").read_text()
            for line in ("opt-level = 1", "overflow-checks = true", "debug-assertions = true", 'panic = "unwind"'):
                self.assertIn(line, toml)

    def test_unchanged_files_keep_mtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            mz.materialize_candidate(self.task, "a", tmp)
            main = Path(tmp, "runner/src/main.rs")
            before = main.stat().st_mtime_ns
            mz.materialize_candidate(self.task, "b", tmp)
            self.assertEqual(main.stat().st_mtime_ns, before)
            self.assertEqual(Path(tmp, "candidate/src/lib.rs").read_text(), "b")

    def test_task_meta(self):
        src = mz.task_meta_source({"id": "x_y", "cases": 7, "case_timeout_ms": 9})
        self.assertIn('TASK_ID: &str = "x_y"', src)
        self.assertIn("DEFAULT_CASES: u64 = 7", src)
        self.assertIn("CASE_TIMEOUT_MS: u64 = 9", src)


if __name__ == "__main__":
    unittest.main()
