import json
import os
import shutil
import tempfile
import unittest

import accept
import extract_tasks as ex
import fixture

GOOD = '''#[test]
fn boundary_returns_a_unchanged() {
    // at the limit the function returns a, it must not add b
    assert_eq!(cap_add(10, 5), 10);
}
'''
BOTH_PASS = '''#[test]
fn small_adds() {
    assert_eq!(cap_add(1, 2), 3);
}
'''
BOTH_FAIL = '''#[test]
fn wrong_expectation() {
    assert_eq!(cap_add(1, 2), 4);
}
'''
NOT_CALLED = '''#[test]
fn never_touches_it() {
    assert_eq!(1 + 1, 3);
}
'''


class StaticTests(unittest.TestCase):
    def test_good_test_passes(self):
        name, probs = accept.static_check(GOOD)
        self.assertEqual(name, "boundary_returns_a_unchanged")
        self.assertEqual(probs, [])

    def test_forbidden_things(self):
        for bad in ['std::fs::read("x");', 'let _ = std::process::Command::new("ls");',
                    'let t = std::time::Instant::now();', 'let x = include_str!("a");',
                    'std::thread::sleep(d);', 'println!("hi");', 'let r = rand::random::<u8>();']:
            src = "#[test]\nfn t() {\n    %s\n}\n" % bad
            _, probs = accept.static_check(src)
            self.assertTrue(probs, bad)

    def test_std_allowlist(self):
        for bad in ["use std::{fs, env};", "use std as s;", "use std::path::Path;", "use std::io::Read;", "use core::time::Duration;"]:
            self.assertTrue(accept.static_check(bad + "\n#[test]\nfn t() {}")[1], bad)
        for good in ["use std::collections::HashMap;", "use std::fmt::Write;", "use std::cmp::Ordering;"]:
            self.assertEqual(accept.static_check(good + "\n#[test]\nfn t() {}")[1], [], good)
        self.assertEqual(accept.static_check("#[test]\nfn t() { let v: Vec<u8> = std::vec::Vec::new(); assert!(v.is_empty()); }")[1], [])

    def test_string_content_is_not_flagged(self):
        src = '#[test]\nfn t() {\n    assert_eq!("std::fs and Command", "x");\n}\n'
        # the assertion would fail, but the scan only looks at code
        self.assertEqual(accept.static_check(src)[1], [])

    def test_shape_rules(self):
        self.assertTrue(accept.static_check("fn t() {}")[1])  # no #[test]
        self.assertTrue(accept.static_check("#[test]\n#[ignore]\nfn t() {}")[1])
        self.assertTrue(accept.static_check("#[test]\nfn a() {}\n#[test]\nfn b() {}")[1])
        self.assertTrue(accept.static_check("#[test]\n#[should_panic]\nfn a() {}")[1])
        self.assertTrue(accept.static_check("#[test]\nfn a() {}\nstruct S;")[1])
        self.assertTrue(accept.static_check("use foo::*;\n#[test]\nfn a() {}")[1])
        self.assertEqual(accept.static_check("use super::*;\n#[test]\nfn a() {}")[1], [])


class EditTests(unittest.TestCase):
    def test_apply_diff_by_content(self):
        out = accept.apply_diff(fixture.LIB, fixture.DIFF)
        self.assertIn("if a > /* ~ changed by cargo-mutants ~ */ LIMIT", out)
        self.assertNotIn("if a >= LIMIT", out)

    def test_apply_diff_rejects_stale(self):
        with self.assertRaises(ValueError):
            accept.apply_diff(fixture.LIB.replace("a >= LIMIT", "a >= 5"), fixture.DIFF)

    def test_insert_probe(self):
        out = accept.insert_probe(fixture.LIB, 13, "t")
        self.assertIn(accept.PROBE, out)
        i = out.index(accept.PROBE)
        self.assertLess(out.index("pub fn cap_add"), i)
        self.assertLess(i, out.index("if a >= LIMIT"))

    def test_insert_test_in_existing_module(self):
        pl = {"kind": "inline", "module": "tests", "existing_module": True}
        out = accept.insert_test(fixture.LIB, pl, GOOD)
        self.assertLess(out.index("fn helper_adds"), out.index("fn boundary_returns"))
        self.assertTrue(out.rstrip().endswith("}"))

    def test_insert_test_new_module(self):
        pl = {"kind": "inline", "module": "mk_tests", "existing_module": False}
        out = accept.insert_test("fn f() {}\n", pl, "use std::mem;\n#[test]\nfn t() {}\n")
        self.assertIn("#[cfg(test)]\nmod mk_tests {\n    use super::*;\n    use std::mem;", out)

    def test_classify_run(self):
        ok = {"status": "exit", "code": 0, "out": "test tests::t ... ok\n"}
        bad = {"status": "exit", "code": 101, "out": "test t ... FAILED\n"}
        ce = {"status": "exit", "code": 101, "out": "error[E0425]: cannot find\nerror: could not compile `x`\n"}
        self.assertEqual(accept.classify_run(ok, "t"), "pass")
        self.assertEqual(accept.classify_run(bad, "t"), "fail")
        self.assertEqual(accept.classify_run(ce, "t"), "build_error")
        self.assertEqual(accept.classify_run(ok, "other"), "not_run")
        self.assertEqual(accept.classify_run({"status": "timeout", "code": -9, "out": ""}, "t"), "timeout")

    def test_scan_hook_is_called_and_can_reject(self):
        task = {"context": {"placement": {"kind": "inline"}}}
        v = accept.accept(task, GOOD, "/nonexistent", scan_hook=lambda s, t: ["nope"])
        self.assertFalse(v["accepted"])
        self.assertEqual(v["stage"], "a_scan_hook")


@unittest.skipUnless(shutil.which("cargo"), "needs cargo")
class EndToEnd(unittest.TestCase):
    """Real cargo runs on the tiny fixture crate (no dependencies, offline)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.proj = os.path.join(cls.tmp.name, "proj")
        fixture.make_project(cls.proj)
        mo = fixture.make_mutants_out(cls.proj, os.path.join(cls.tmp.name, "mutants.out"))
        out = os.path.join(cls.tmp.name, "t.jsonl")
        ex.main(["--mutants-out", mo, "--src", cls.proj, "--out", out])
        with open(out) as fh:
            cls.task = json.loads(fh.readline())
        cls.target = os.path.join(cls.tmp.name, "target")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_it(self, src, **kw):
        return accept.accept(self.task, src, self.proj, reps=2, timeout=120, target_dir=self.target, **kw)

    def test_good_test_accepted(self):
        v = self.run_it("use tiny::cap_add;\n" + GOOD)
        self.assertTrue(v["accepted"], v)
        self.assertTrue(all(v["checks"].values()))

    def test_passes_on_both_rejected(self):
        v = self.run_it("use tiny::cap_add;\n" + BOTH_PASS)
        self.assertFalse(v["accepted"])
        self.assertEqual(v["stage"], "d_fails_on_mutant")

    def test_fails_on_both_rejected(self):
        v = self.run_it("use tiny::cap_add;\n" + BOTH_FAIL)
        self.assertFalse(v["accepted"])
        self.assertEqual(v["stage"], "c_passes_real")

    def test_compile_error_rejected(self):
        v = self.run_it("#[test]\nfn t() { nonsense(); }\n")
        self.assertEqual(v["stage"], "b_compiles")

    def test_project_is_restored(self):
        def lib():
            with open(os.path.join(self.proj, "src", "lib.rs")) as fh:
                return fh.read()
        before = lib()
        self.run_it("use tiny::cap_add;\n" + GOOD)
        self.assertEqual(lib(), before)
        self.assertFalse([f for f in os.listdir(os.path.join(self.proj, "tests")) if f.startswith("mk_")])


if __name__ == "__main__":
    unittest.main()
