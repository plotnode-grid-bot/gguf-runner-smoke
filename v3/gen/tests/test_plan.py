"""Workflow input checks and the hidden seed."""
import json
import tempfile
import unittest
from pathlib import Path

from v3.gen import plan


class PlanTest(unittest.TestCase):
    def test_good_inputs(self):
        p = plan.check("qwen35-4b, gemma4-e2b", "grid_walk,ring_ops", "2", "v3-whole-fn-1", "1024")
        self.assertEqual(p["models"], ["qwen35-4b", "gemma4-e2b"])
        self.assertEqual(p["tasks"], ["grid_walk", "ring_ops"])
        self.assertEqual(p["samples"], 2)

    def test_all_tasks(self):
        p = plan.check("qwen35-4b", "all", "1", "v3-body-only-1", "512")
        self.assertEqual(p["tasks"], plan.catalog_tasks())
        self.assertGreaterEqual(len(p["tasks"]), 15)

    def test_pool_models_are_allowed(self):
        self.assertEqual(plan.check("qwen25-coder-3b", "all", "1", "v3-whole-fn-1", "512")["models"],
                         ["qwen25-coder-3b"])

    def test_bad_inputs_list_every_problem(self):
        with self.assertRaises(ValueError) as ctx:
            plan.check("nope,../x", "grid_walk,missing", "0", "v9", "10")
        msg = str(ctx.exception)
        for part in ("'nope'", "'../x'", "'missing'", "samples", "protocol", "n_predict"):
            self.assertIn(part, msg)

    def test_seed(self):
        a = plan.hidden_seed("1", "1", b"x" * 16)
        self.assertEqual(a, plan.hidden_seed("1", "1", b"x" * 16))
        self.assertNotEqual(a, plan.hidden_seed("1", "2", b"x" * 16))
        self.assertNotEqual(plan.hidden_seed("1", "1"), plan.hidden_seed("1", "1"))
        self.assertTrue(0 <= a < 2 ** 63)

    def test_cli_output_and_expected(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.txt"
            import contextlib
            import io
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = plan.main(["check", "--models", "qwen35-4b", "--tasks", "grid_walk", "--samples", "2",
                                "--protocol", "v3-whole-fn-1", "--n-predict", "1024", "--github-output", str(out)])
            self.assertEqual(rc, 0)
            lines = dict(line.split("=", 1) for line in out.read_text().splitlines())
            self.assertEqual(json.loads(lines["models"]), ["qwen35-4b"])
            self.assertTrue(lines["seed"].isdigit())
            self.assertNotIn(lines["seed"], buf.getvalue())
            exp = Path(tmp) / "expected.json"
            plan.main(["expected", "--models", "a,b", "--tasks", "t1,t2", "--samples", "3", "--out", str(exp)])
            self.assertEqual(json.loads(exp.read_text()),
                             {"models": ["a", "b"], "tasks": ["t1", "t2"], "samples": ["s0", "s1", "s2"]})


if __name__ == "__main__":
    unittest.main()
