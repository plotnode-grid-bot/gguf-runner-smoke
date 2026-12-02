"""Pipeline tests with the LocalSandbox (not a security boundary).

These compile real Rust with the local cargo. Set V3_REQUIRE_CARGO=1 to make
a missing cargo an error instead of a skip (CI does this).
"""
import os
import unittest

from v3.eval.sandbox import LocalSandbox
from v3.eval.hashing import text_sha256
from v3.eval.tests.fixture import HOSTILE, TASKS, evaluator, have_cargo, record
from v3.schema.grade import validate_grade

NEED = os.environ.get("V3_REQUIRE_CARGO") == "1"


@unittest.skipUnless(have_cargo() or NEED, "cargo not installed")
class LocalPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ev = evaluator(LocalSandbox(), cases=50, run_timeout=30)

    def grade(self, rec, **kw):
        g, trace = self.ev.evaluate(rec, **kw)
        validate_grade(g)
        return g, trace

    def test_pass(self):
        g, _ = self.grade(record("good"))
        self.assertEqual(g["status"], "pass", g)
        names = [s["name"] for s in g["stages"]]
        self.assertEqual(names, ["validate", "extract", "scan", "materialize", "check", "build_runner",
                                 "judge", "run_public", "run_hidden"])
        self.assertEqual(g["stages"][-1]["result"]["cases_planned"], 53)

    def test_wrong_answer(self):
        no_swap = (TASKS / "clamp_add" / "wrong" / "no_swap.rs").read_text()
        g, _ = self.grade(record(no_swap))
        self.assertEqual(g["status"], "wrong_answer", g)
        hidden = [s for s in g["stages"] if s["name"] == "run_hidden"][0]
        self.assertGreater(hidden["result"]["mismatches"], 0)
        self.assertTrue(all(set(f) == {"index"} for f in hidden["failures"]), "hidden inputs must be dropped")

    def test_behaviour_hash(self):
        """Same behaviour on hidden cases, same hash; a wrong answer differs; no run, no hash."""
        good1, _ = self.grade(record("good", sample="s1"))
        good2, _ = self.grade(record("good", sample="s2"))
        self.assertRegex(good1["behaviour_hash"], "^[0-9a-f]{64}$")
        self.assertEqual(good1["behaviour_hash"], good2["behaviour_hash"])
        no_swap = (TASKS / "clamp_add" / "wrong" / "no_swap.rs").read_text()
        wrong, _ = self.grade(record(no_swap))
        self.assertRegex(wrong["behaviour_hash"], "^[0-9a-f]{64}$")
        self.assertNotEqual(wrong["behaviour_hash"], good1["behaviour_hash"])
        broken, _ = self.grade(record("compile_error"))
        self.assertIsNone(broken["behaviour_hash"])

    def test_compile_error(self):
        g, _ = self.grade(record("compile_error"))
        self.assertEqual(g["status"], "compile_error", g)
        self.assertIn("E0308", g["rustc_codes"])
        self.assertIn("src/lib.rs", g["diagnostics"])
        self.assertNotIn("/tmp/", g["diagnostics"])
        self.assertNotIn("reference", g["diagnostics"])

    def test_autofix(self):
        g, _ = self.grade(record("autofix"))
        self.assertEqual(g["status"], "pass", g)
        self.assertTrue(g.get("autofix_applied"))
        self.assertIn("let mut s", g["sources"]["fixed"])
        self.assertNotIn("let mut s", g["sources"]["extracted"])
        recheck = [s for s in g["stages"] if s["name"] == "recheck"][0]
        self.assertIn("E0384", recheck["diagnostics_before"])

    def test_signature_mismatch(self):
        g, _ = self.grade(record("signature"))
        self.assertEqual(g["status"], "signature_mismatch", g)
        self.assertNotIn("driver", g["diagnostics"])
        self.assertNotIn("runner", g["diagnostics"])
        self.assertIn("pub fn clamp_add(a: i32", g["diagnostics"])

    def test_spin_is_timeout(self):
        g, _ = self.grade(record("spin"))
        self.assertEqual(g["status"], "timeout", g)

    def test_forged_lines_on_stdout_are_ignored(self):
        for name in ("forge", "fake_stdout"):
            with self.subTest(name=name):
                g, trace = self.grade(record(name))
                self.assertEqual(g["status"], "wrong_answer", g)
                self.assertIn("CHECKER_RESULT", trace["run_public"].stdout + trace["run_public"].stderr)

    def test_stack_overflow_is_wrong_answer(self):
        g, _ = self.grade(record("stack_overflow"))
        self.assertEqual(g["status"], "wrong_answer", g)
        self.assertIn("runner exit", g["detail"])

    def test_include_str_without_scan_finds_no_reference(self):
        # The candidate workspace has no reference, so the read fails. The
        # compiler's own autofix points it at the candidate's lib.rs instead,
        # which holds nothing secret, and the answers are wrong.
        g, trace = self.grade(record("include_ref"), _bypass_scan=True)
        self.assertIn("No such file", g["diagnostics"])
        self.assertEqual(g["status"], "wrong_answer", g)
        self.assertNotIn("saturating_add(b).clamp(lo, hi)", trace["run_public"].stdout)

    def test_judge_is_built_once_per_task(self):
        before = len(list(self.ev.judges.dir.rglob("judge")))
        self.grade(record("good", sample="again"))
        self.assertEqual(len(list(self.ev.judges.dir.rglob("judge"))), max(before, 1))

    def test_banned_before_compile(self):
        for name in ("fs_probe", "include_ref", "tcp", "threads", "sleep_forever"):
            with self.subTest(name=name):
                g, trace = self.grade(record(name))
                self.assertEqual(g["status"], "banned_construct", g)
                self.assertNotIn("check", trace)

    def test_extraction_failed_and_truncated(self):
        g, _ = self.grade(record("no code here", fenced=False))
        self.assertEqual(g["status"], "extraction_failed")
        g, _ = self.grade(record("pub fn clamp_add(a: i32", stop_reason="length"))
        self.assertEqual(g["status"], "truncated")

    def test_result_fields_in_candidate_are_ignored(self):
        rec = record("compile_error", status="pass", passed=True, grade={"status": "pass"})
        g, _ = self.grade(rec)
        self.assertEqual(g["status"], "compile_error")

    def test_invalid_record_is_infra(self):
        g, _ = self.ev.evaluate({"model": "m", "task": "clamp_add"})
        self.assertEqual(g["status"], "infra")
        g, _ = self.ev.evaluate(record("good", temperature="hot"))
        self.assertEqual(g["status"], "infra")

    def test_generation_error_is_infra(self):
        for raw in ("", "```rust\npub fn clamp_add(a: i32"):
            rec = record("good", stop_reason="error")
            rec["raw_completion"] = raw
            g, _ = self.grade(rec)
            self.assertEqual(g["status"], "infra", g)
            self.assertIn("generation failed", g["detail"])

    def test_body_only_protocol_uses_wrapped_completion(self):
        good = (HOSTILE / "good.rs").read_text()
        body = good[good.index("{") + 1:good.rindex("}")]
        rec = record(body, fenced=True, protocol="v3-body-only-1")
        rec["wrapped_completion"] = f"```rust\n{good}```\n"
        g, _ = self.grade(rec)
        self.assertEqual(g["status"], "pass", g)
        self.assertEqual(g["extracted_from"], "wrapped_completion")
        self.assertEqual(g["candidate"]["raw_sha256"], text_sha256(rec["raw_completion"]))
        rec["protocol"] = "other"
        g, _ = self.grade(rec)
        self.assertEqual(g["extracted_from"], "raw_completion")
        self.assertEqual(g["status"], "extraction_failed")

    def test_unknown_task_is_infra(self):
        g, _ = self.ev.evaluate(record("good", task="nope"))
        self.assertEqual(g["status"], "infra")


if __name__ == "__main__":
    unittest.main()
