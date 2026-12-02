import json
import os
import tempfile
import unittest

import extract_tasks as ex
import fixture


class ExtractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.proj = os.path.join(cls.tmp.name, "proj")
        fixture.make_project(cls.proj)
        cls.mo = fixture.make_mutants_out(cls.proj, os.path.join(cls.tmp.name, "mutants.out"))
        cls.out = os.path.join(cls.tmp.name, "tasks.jsonl")
        ex.main(["--mutants-out", cls.mo, "--src", cls.proj, "--out", cls.out])
        with open(cls.out) as fh:
            cls.recs = [json.loads(l) for l in fh]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_only_survivors_become_records(self):
        self.assertEqual(len(self.recs), 1)

    def test_function_and_diff(self):
        r = self.recs[0]
        self.assertEqual(r["function_name"], "cap_add")
        self.assertTrue(r["function_source"].startswith("/// Adds up to the limit."))
        self.assertIn("helper(a, b)", r["function_source"])
        self.assertIn("a >= LIMIT", "".join(r["mutated_before"]))
        self.assertIn("a >", "".join(r["mutated_after"]))
        self.assertLess(len(r["mutant_diff_short"]), len(r["mutant_diff"]))

    def test_siblings_are_signatures_only(self):
        sigs = {s["name"]: s["signature"] for s in self.recs[0]["siblings"]}
        self.assertIn("helper", sigs)
        self.assertNotIn("a + b", sigs["helper"])
        self.assertIn("LIMIT", sigs)
        self.assertNotIn("cap_add", sigs)  # not itself

    def test_placement_prefers_tests_dir_for_public_api(self):
        r = self.recs[0]
        self.assertEqual(r["context"]["placement"]["kind"], "tests_file")
        self.assertEqual(r["context"]["target"]["kind"], "test")
        self.assertEqual(r["context"]["suggested_import"], "use tiny::cap_add;")
        self.assertEqual(len(r["context"]["examples"]), 1)

    def test_token_estimate_and_prompt(self):
        r = self.recs[0]
        text, trims = ex.render_prompt(r, 2500)
        self.assertEqual(trims, [])
        self.assertEqual(r["prompt_tokens_full"], ex.est_tokens(text))
        self.assertIn("```diff", text)

    def test_trimming_kicks_in_for_tiny_budget(self):
        _, trims = ex.render_prompt(self.recs[0], 50)
        self.assertTrue(trims)

    def test_shrink_diff_keeps_change(self):
        s = ex.shrink_diff(fixture.DIFF, 1)
        self.assertIn("-    if a >= LIMIT {", s)
        self.assertLess(s.count("\n"), fixture.DIFF.count("\n"))

    def test_long_function_is_windowed_before_context_is_dropped(self):
        r = dict(self.recs[0])
        r["function_source"] = "\n".join(["pub fn cap_add() {"] + ["    do_something_long();"] * 700 + ["}"])
        r["mutant_line_in_function"] = 150
        _, trims = ex.render_prompt(r, 2500)
        self.assertEqual(trims[0], "window_function")

    def test_window_function(self):
        src = "\n".join(["fn big() {"] + ["    x();"] * 100 + ["}"])
        w = ex.window_function(src, 50, radius=5)
        self.assertIn("omitted", w)
        self.assertLess(w.count("\n"), 30)


if __name__ == "__main__":
    unittest.main()
