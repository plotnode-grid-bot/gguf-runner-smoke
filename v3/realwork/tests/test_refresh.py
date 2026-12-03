"""refresh.py: cargo-mutants filters and the fate of old kept mutants on a new commit (no cargo run)."""
import re
import tempfile
import unittest
from pathlib import Path

from v3.realwork import refresh as RF


def old_rec(tid, name, before, fn_src, fn_start, line, short="f"):
    return {"id": tid, "package": "p", "mutant_name": name, "mutated_before": before, "function_source": fn_src,
            "function_span": [fn_start, fn_start + 5], "line": line, "function_short_name": short}


def mutant(name, line, fn_start):
    f, ln, desc = RF.split_name(name)
    return {"name": name, "file": f, "span": {"start": {"line": line}},
            "function": {"span": {"start": {"line": fn_start}}}}


class Filters(unittest.TestCase):
    def test_rust_escape(self):
        self.assertEqual(RF.rx_escape('replace f -> &str with "x".into()'),
                         'replace f \\-> \\&str with "x"\\.into\\(\\)')
        rx = "^" + RF.rx_escape("a.rs") + r":\d+:\d+: " + RF.rx_escape("replace + with * in g") + "$"
        self.assertTrue(re.match(rx, "a.rs:10:4: replace + with * in g"))
        self.assertFalse(re.match(rx, "a.rs:10:4: replace + with * in gg"))

    def test_filters_from_kept_and_from_lock(self):
        tasks = {"t1": {"package": "p", "mutant_name": "crates/p/src/a.rs:3:9: replace > with >= in f"},
                 "t2": {"package": "q", "mutant_name": "crates/q/src/b.rs:3:9: replace > with >= in g"}}
        self.assertEqual(RF.filters(tasks, ["t1", "t2"], "p"),
                         [r"^crates/p/src/a\.rs:\d+:\d+: replace > with >= in f$"])
        lock = ("# comment\ncrates/p/src/a.rs\tf\treplace > with >= in f\tabc\n"
                "crates/p/src/a.rs\tf\treplace > with >= in f\tabc\n"
                "crates/pp/src/x.rs\th\tdelete ! in h\tdef\n")
        self.assertEqual(RF.lock_filters(lock, "crates/p"), [r"^crates/p/src/a\.rs:\d+:\d+: replace > with >= in f$"])


class Fate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src = Path(self.tmp.name)
        (self.src / "a.rs").write_text("fn f(x: u32) -> bool {\n    let y = 1;\n    x > 9\n}\n"
                                       "fn g(x: u32) -> u32 {\n    x + 1\n}\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_fates(self):
        fsrc = "fn f(x: u32) -> bool {\n    x > 9\n}"
        old = {
            "a": old_rec("a", "a.rs:2:7: replace > with >= in f", ["    x > 9"], fsrc, 1, 2),
            "b": old_rec("b", "a.rs:5:7: replace + with * in g", ["    x + 1"], "fn g(x: u32) -> u32 {\n    x + 1\n}",
                         4, 5, "g"),
            "c": old_rec("c", "a.rs:9:1: replace h -> u8 with 0", ["    7"], "fn h() -> u8 {\n    7\n}", 8, 9, "h"),
        }
        outcomes = [(mutant("a.rs:3:7: replace > with >= in f", 3, 1), "MissedMutant"),
                    (mutant("a.rs:6:7: replace + with * in g", 6, 5), "CaughtMutant")]
        new_tasks = {"n1": {"id": "n1", "mutant_name": "a.rs:3:7: replace > with >= in f",
                            "function_source": "fn f(x: u32) -> bool {\n    let y = 1;\n    x > 9\n}"}}
        fates, pairs = RF.match(old, ["a", "b", "c"], outcomes, new_tasks, self.src)
        self.assertEqual(fates["a"]["fate"], "survives_changed")  # a new line went into f
        self.assertEqual(pairs, {"a": "n1"})
        self.assertEqual(fates["b"]["fate"], "killed_by_own_tests")
        self.assertEqual(fates["c"]["fate"], "gone")
        self.assertIn("no longer", fates["c"]["why"])

    def test_multi_line_body_uses_its_first_line(self):
        old = {"a": old_rec("a", "a.rs:2:5: replace g -> u32 with 0", ["    x + 1", "    // more"],
                            "fn g(x: u32) -> u32 {\n    x + 1\n}", 4, 5, "g")}
        outcomes = [(mutant("a.rs:6:5: replace g -> u32 with 0", 6, 5), "CaughtMutant")]
        fates, _ = RF.match(old, ["a"], outcomes, {}, self.src)
        self.assertEqual(fates["a"]["fate"], "killed_by_own_tests")


if __name__ == "__main__":
    unittest.main()
