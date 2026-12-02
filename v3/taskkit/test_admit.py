import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import admit
import materialize as mz

TASKS = Path(__file__).resolve().parent.parent / "tasks"


class ScanTests(unittest.TestCase):
    def test_clean(self):
        src = 'pub fn f(s: &str) -> usize { // std::fs in a comment\n let t = "std::env"; s.len() }\n'
        self.assertEqual(admit.scan_source(src), [])

    def test_forbidden(self):
        for bad in ("unsafe { }", "std::fs::read(\"x\")", "use std::{env};", "std::process::exit(0)",
                    "include_str!(\"a\")", "std::thread::spawn(|| 1)", "use std::net::TcpStream;"):
            self.assertTrue(admit.scan_source(f"fn f() {{ {bad} }}"), bad)

    def test_attributes(self):
        self.assertTrue(admit.scan_source('#[path = "../x.rs"] mod x;'))
        self.assertTrue(admit.scan_source("#[no_mangle] pub fn f() {}"))
        self.assertEqual(admit.scan_source("#[derive(Debug)] struct A;"), [])
        self.assertEqual(admit.scan_source('#[cfg(feature = "judge")] fn f() {}'), [])

    def test_foreign_import(self):
        self.assertTrue(admit.scan_source("use regex::Regex;"))
        self.assertEqual(admit.scan_source("use std::collections::VecDeque;"), [])

    def test_lifetimes_and_chars(self):
        src = "fn f<'a>(s: &'a str) -> char { let c = '\"'; let d = b'\\\\'; c }"
        self.assertEqual(admit.scan_source(src), [])

    def test_raw_strings(self):
        self.assertEqual(admit.scan_source('fn f() -> &\'static str { r#"unsafe "fs""# }'), [])

    def test_all_task_files_are_clean(self):
        for f in TASKS.glob("*/*.rs"):
            if f.name == "driver.rs":
                continue
            self.assertEqual(admit.scan_source(f.read_text()), [], f)
        for f in TASKS.glob("*/wrong/*.rs"):
            self.assertEqual(admit.scan_source(f.read_text()), [], f)


class ResultTests(unittest.TestCase):
    def test_parse_last_line(self):
        out = 'noise\nCHECKER_RESULT {"a":1}\nmore\nCHECKER_RESULT {"a":2}\n'
        self.assertEqual(admit.parse_result(out), {"a": 2})

    def test_parse_missing_or_bad(self):
        self.assertIsNone(admit.parse_result("nothing"))
        self.assertIsNone(admit.parse_result("CHECKER_RESULT {bad"))

    def test_passes(self):
        good = {"cases_run": 3, "cases_planned": 3, "mismatches": 0, "panics": 0, "timed_out": False}
        self.assertTrue(admit.passes(good))
        for key, val in (("cases_run", 2), ("mismatches", 1), ("panics", 1), ("timed_out", True)):
            self.assertFalse(admit.passes(dict(good, **{key: val})), key)
        self.assertFalse(admit.passes(None))

    def test_compare_dumps(self):
        ref = [(0, "a"), (1, "b"), (2, "c"), (3, "d")]
        cand = [(0, "a"), (1, "x"), (2, "c"), (3, "y")]
        self.assertEqual(admit.compare_dumps(ref, cand, 2), (1, 1))

    def test_top_share(self):
        rows = [(0, "e"), (1, "a"), (2, "a"), (3, "b")]
        self.assertAlmostEqual(admit.top_share(rows, 1), 2 / 3)

    def test_unescape(self):
        self.assertEqual(admit.unescape_line("a\\tb\\\\n\\n"), "a\tb\\n\n")


class PromptTests(unittest.TestCase):
    task = {"entry": "f", "signature": "pub fn f(s: &str) -> bool"}

    def test_literals(self):
        self.assertEqual(admit.debug_string_literals('f("a\\"b", "\\u{e9}\\n")'), ['a"b', "é\n"])

    def test_signature(self):
        probs = admit.prompt_problems("Write f.\npub fn f(s: &str) -> bool\n", self.task, [], [])
        self.assertTrue(probs)

    def test_quoted_edge_case(self):
        probs = admit.prompt_problems('Example: "abc(" is false.', self.task, ['f("abc(")'], [])
        self.assertTrue(probs)

    def test_public_example_not_an_edge_case(self):
        probs = admit.prompt_problems("x", self.task, ['f("abc")'], ['f("abc")'])
        self.assertTrue(probs)

    def test_bare_constant_allowed(self):
        probs = admit.prompt_problems("The limit is 65535.", self.task, ['f("65535")'], [])
        self.assertEqual(probs, [])

    def test_fragment_of_public_example_allowed(self):
        probs = admit.prompt_problems('Example: "1.02" and "1.2".', self.task,
                                      ['f("1.+2", "1.2")'], ['f("1.02", "1.2")'])
        self.assertEqual(probs, [])


@unittest.skipUnless(shutil.which("cargo"), "cargo not installed")
class JudgeEndToEndTests(unittest.TestCase):
    """Build the judge for accept_if_current once and feed it crafted files."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        ws = Path(cls.tmp.name, "ws")
        mz.materialize_judge(TASKS / "accept_if_current", ws)
        env = dict(os.environ, CARGO_TARGET_DIR=str(Path(cls.tmp.name, "target")))
        subprocess.run(["cargo", "build", "--offline", "--release", "--quiet", "-p", "judge"],
                       cwd=ws, env=env, check=True)
        cls.judge = Path(cls.tmp.name, "target", "release", "judge")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def judge_file(self, text):
        f = Path(self.tmp.name, "out.tsv")
        f.write_text(text)
        p = subprocess.run([str(self.judge), "--mode", "public", "--outputs", str(f)],
                           capture_output=True, text=True, check=True)
        return admit.parse_result(p.stdout)

    def test_correct(self):
        r = self.judge_file("0\tSome(5)\n1\tNone\n")
        self.assertTrue(admit.passes(r))
        self.assertEqual(r["missing"], 0)

    def test_mismatch_and_panic(self):
        r = self.judge_file("0\tPANIC\n1\tSome(4)\n")
        self.assertEqual((r["mismatches"], r["panics"], r["cases_run"]), (2, 1, 2))
        self.assertEqual(r["failures"][0]["got"] in ("PANIC", "Some(4)"), True)

    def test_partial_file(self):
        r = self.judge_file("0\tSome(5)\n")
        self.assertEqual((r["cases_run"], r["missing"], r["mismatches"]), (1, 1, 1))
        self.assertEqual(r["cases_run"] + r["missing"], r["cases_planned"])
        self.assertEqual(r["failures"][0]["got"], "MISSING")
        r = self.judge_file("")
        self.assertEqual((r["cases_run"], r["missing"], r["mismatches"]), (0, 2, 1))
        self.assertFalse(admit.passes(r))

    def test_timeout_stops(self):
        r = self.judge_file("0\tTIMEOUT\n1\tNone\n")
        self.assertTrue(r["timed_out"])
        self.assertEqual(r["cases_run"], 1)

    def test_garbage_lines_ignored(self):
        r = self.judge_file("junk\n0\tSome(5)\nCHECKER_RESULT {}\n1\tNone\n")
        self.assertTrue(admit.passes(r))

    def test_list_inputs(self):
        p = subprocess.run([str(self.judge), "--mode", "hidden", "--cases", "3", "--list-inputs"],
                           capture_output=True, text=True, check=True)
        lines = [l for l in p.stdout.splitlines() if l.startswith("INPUT ")]
        self.assertGreater(len(lines), 3)

    def test_same_seed_same_inputs(self):
        run = lambda seed: subprocess.run(
            [str(self.judge), "--mode", "hidden", "--seed", str(seed), "--cases", "50", "--list-inputs"],
            capture_output=True, text=True, check=True).stdout
        self.assertEqual(run(7), run(7))
        self.assertNotEqual(run(7), run(8))


if __name__ == "__main__":
    unittest.main()
