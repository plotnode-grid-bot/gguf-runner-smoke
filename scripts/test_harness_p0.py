import shutil
import tempfile
import unittest
from pathlib import Path

import harness as h

RAW = """warning: unused variable: `y`
 --> src/lib.rs:2:9
  |
2 |     let y = 1;
  |         ^ help: if this is intentional, prefix it with an underscore: `_y`

error[E0308]: mismatched types
  --> src/lib.rs:5:5
   |
4  | pub fn f(x: u32) -> u64 {
   |                     --- expected `u64` because of return type
5  |     x
   |     ^ expected `u64`, found `u32`
   |
help: you can convert a `u32` to a `u64`
   |
5  |     x.into()
   |      +++++++

error: aborting due to 1 previous error; 1 warning emitted
"""


class Sanitize(unittest.TestCase):
    def test_source_and_suggestion_lines_kept(self):
        out = h.sanitize_diagnostics(RAW, limit=5000)
        self.assertIn("4  | pub fn f(x: u32) -> u64 {", out)
        self.assertIn("5  |     x.into()", out)
        self.assertIn("+++++++", out)

    def test_errors_before_warnings(self):
        out = h.sanitize_diagnostics(RAW, limit=5000)
        self.assertLess(out.index("E0308"), out.index("unused variable"))

    def test_small_limit_cuts_warnings_not_errors(self):
        out = h.sanitize_diagnostics(RAW, limit=200)
        self.assertIn("E0308", out)
        self.assertNotIn("unused variable", out)

    def test_diff_style_suggestion_lines(self):
        out = h.sanitize_diagnostics("error[E0599]: x\n  |\n7 -     a\n7 +     b\n", limit=500)
        self.assertIn("7 +     b", out)
        self.assertIn("7 -     a", out)

    def test_still_withholds_hidden_material(self):
        for leak in ("--> tests/check.rs:3", "tasks/rung2/x", "test result: FAILED"):
            self.assertEqual(h.sanitize_diagnostics("error: x\n" + leak), h.WITHHELD)


class Combine(unittest.TestCase):
    def test_totals_recomputed_and_attempts_kept(self):
        a = {"prompt_tokens": 100, "eval_tokens": 50, "prompt_ms": 1000.0, "eval_ms": 2000.0,
             "total_tokens": 150, "total_ms": 3000.0, "elapsed_sec": 5.0, "hit_cap": False}
        b = {"prompt_tokens": 300, "eval_tokens": 70, "prompt_ms": 500.0, "eval_ms": 1500.0,
             "total_tokens": 370, "total_ms": 2000.0, "elapsed_sec": 4.0, "hit_cap": True}
        out = h.combine_measures(a, b)
        self.assertEqual(out["prompt_tokens"], 400)
        self.assertEqual(out["eval_tokens"], 120)
        self.assertEqual(out["total_tokens"], 520)
        self.assertEqual(out["total_ms"], 5000.0)
        self.assertEqual(out["attempts"], [a, b])
        self.assertTrue(out["hit_cap"])

    def test_missing_counts_give_none_total(self):
        out = h.combine_measures({"prompt_tokens": 1}, {"prompt_tokens": 2})
        self.assertIsNone(out["total_tokens"])

    def test_single_attempt(self):
        out = h.combine_measures({"eval_tokens": 3}, None)
        self.assertEqual(out["attempts"], [{"eval_tokens": 3}])


class CheckEnv(unittest.TestCase):
    def test_warnings_allowed(self):
        env = h.check_env(Path("/tmp/x"))
        self.assertEqual(env["RUSTFLAGS"], "-A warnings")

    @unittest.skipUnless(shutil.which("cargo"), "needs cargo")
    def test_cargo_prints_no_warnings(self):
        import subprocess
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "src").mkdir()
        (d / "Cargo.toml").write_text('[package]\nname = "sol"\nversion = "0.1.0"\nedition = "2021"\n')
        (d / "src" / "lib.rs").write_text("pub fn f() { let y = 1; }\n")
        run = subprocess.run(["cargo", "check", "--offline"], cwd=d, env=h.check_env(d), capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertNotIn("unused variable", run.stderr)


if __name__ == "__main__":
    unittest.main()
