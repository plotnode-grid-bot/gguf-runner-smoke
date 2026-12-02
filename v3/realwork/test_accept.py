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


CONST_KILL = '''#[test]
fn is_big_at_the_edge() {
    assert!(is_big(100));
}
'''
CONST_BOTH_PASS = '''#[test]
fn is_big_far_above() {
    assert!(is_big(1000));
}
'''
CONST_NEVER_CALLS = '''#[test]
fn unrelated_and_wrong() {
    assert_eq!(1 + 1, 3);
}
'''
SCALE_KILL = '''#[test]
fn scale_doubles() {
    assert_eq!(scale(3), 6);
}
'''
TWICE_KILL = '''#[test]
fn twice_doubles() {
    assert_eq!(twice(3), 6);
}
'''
CAP_KILL = '''#[test]
fn cap_at_the_edge() {
    assert_eq!(cap(50), 0);
    assert_eq!(cap(49), 49);
}
'''


class ConstFnDetectionTests(unittest.TestCase):
    """The function that holds the mutant is found in the source text."""

    def holder(self, text, needle):
        line = text[:text.index(needle)].count("\n") + 1
        return accept.locate_fn(text, line)

    def test_fixture_fns(self):
        t = fixture.CONST_LIB
        self.assertTrue(accept.fn_is_const(self.holder(t, "    n >= 100")))
        self.assertTrue(accept.fn_is_const(self.holder(t, "self.raw + 1")))   # const unsafe fn in an impl
        self.assertFalse(accept.fn_is_const(self.holder(t, "if a >= 50")))

    def test_variants(self):
        src = (
            "pub struct S;\n"
            "impl S {\n    pub(crate) const fn a() -> u32 {\n        1\n    }\n"
            "    pub fn b() -> u32 {\n        2\n    }\n}\n"
            "pub const unsafe fn c() -> u32 {\n    3\n}\n"
            "pub const LIMIT: u32 = 4;\n"
            "const _: () = {\n    fn inner() -> u32 {\n        5\n    }\n};\n"
            "pub fn after() -> u32 {\n    6\n}\n")
        self.assertTrue(accept.fn_is_const(self.holder(src, "        1\n")))
        self.assertFalse(accept.fn_is_const(self.holder(src, "        2\n")))
        self.assertTrue(accept.fn_is_const(self.holder(src, "    3\n")))
        self.assertFalse(accept.fn_is_const(self.holder(src, "    6\n")))
        # a fn inside `const _: () = { .. }` is not seen by the scanner (not a const fn either)
        self.assertIsNone(self.holder(src, "        5\n"))

    def test_demoted_probe_keeps_offsets_and_lines(self):
        t = fixture.CONST_LIB
        line = t[:t.index("    n >= 100")].count("\n") + 1
        plain = accept.insert_probe(t, line, "x")
        demoted = accept.insert_probe(t, line, "x", demote_const=True)
        self.assertIn("pub const fn is_big", plain)
        self.assertNotIn("pub const fn is_big", demoted)
        self.assertRegex(demoted, r"pub\s+fn is_big")
        self.assertEqual(len(demoted), len(plain))
        self.assertEqual(demoted.count("\n"), plain.count("\n"))
        # only the one fn loses `const`
        self.assertIn("pub const fn scale", demoted)
        # unsafe stays
        line2 = t[:t.index("self.raw + 1")].count("\n") + 1
        self.assertRegex(accept.insert_probe(t, line2, "x", demote_const=True), r"pub\s+unsafe fn peek")

    def test_non_const_probe_text_is_unchanged_by_the_option(self):
        t = fixture.CONST_LIB
        line = t[:t.index("if a >= 50")].count("\n") + 1
        self.assertEqual(accept.insert_probe(t, line, "x"), accept.insert_probe(t, line, "x", demote_const=True))


@unittest.skipUnless(shutil.which("cargo"), "needs cargo")
class ConstFnEndToEnd(unittest.TestCase):
    """Real cargo runs on a tiny crate whose mutants sit in const fns."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.proj = os.path.join(cls.tmp.name, "proj")
        fixture.make_const_project(cls.proj)
        cls.target = os.path.join(cls.tmp.name, "target")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_it(self, fn, src):
        return accept.accept(fixture.const_task(fn), src, self.proj, reps=2, timeout=120, target_dir=self.target)

    def lib(self):
        with open(os.path.join(self.proj, "src", "lib.rs")) as fh:
            return fh.read()

    def test_regression_naive_probe_in_const_fn_does_not_compile(self):
        """The old verdict: the probe in a const fn is a compile error (E0015), so a correct
        test was reported as "the mutant did not compile with the test (not a kill)"."""
        task = fixture.const_task("is_big")
        src_path = os.path.join(self.proj, "src", "lib.rs")
        before = self.lib()
        mtext = accept.apply_diff(before, task["mutant_diff"])
        mtext = accept.insert_probe(mtext, task["line"], "t")          # what the old code did
        env = dict(os.environ, CARGO_NET_OFFLINE="true", CARGO_TARGET_DIR=self.target)
        try:
            with open(src_path, "w") as fh:
                fh.write(mtext)
            r = accept.run(["cargo", "test", "--offline", "--lib", "--no-run"], self.proj, env, 120)
        finally:
            with open(src_path, "w") as fh:
                fh.write(before)
        self.assertNotEqual(r["code"], 0)
        self.assertIn("E0015", r["out"])
        # and now the same correct test is accepted
        v = self.run_it("is_big", CONST_KILL)
        self.assertTrue(v["accepted"], v)

    def test_const_fn_kill_accepted_with_demoted_probe(self):
        v = self.run_it("is_big", CONST_KILL)
        self.assertTrue(v["accepted"], v)
        self.assertEqual(v["status"], "accepted")
        self.assertEqual(v["reach"], "const_fn_demoted_probe")
        self.assertEqual(v["stage"], "accepted")
        for k in ("b_compiles", "c_passes_real", "e_suite_passes", "d_fails_on_mutant", "g_goes_through_function"):
            self.assertIs(v["checks"][k], True, k)

    def test_const_fn_still_needs_the_test_to_kill(self):
        v = self.run_it("is_big", CONST_BOTH_PASS)
        self.assertFalse(v["accepted"])
        self.assertEqual(v["stage"], "d_fails_on_mutant")
        self.assertEqual(v["status"], "rejected")
        self.assertIsNone(v["reach"])

    def test_const_fn_wrong_test_rejected_on_real_code(self):
        v = self.run_it("is_big", CONST_NEVER_CALLS)
        self.assertFalse(v["accepted"])
        self.assertEqual(v["stage"], "c_passes_real")

    def test_const_fn_needed_in_const_context_is_not_checkable(self):
        v = self.run_it("scale", SCALE_KILL)
        self.assertFalse(v["accepted"])
        self.assertEqual(v["status"], "not_checkable")
        self.assertEqual(v["stage"], "g_reach_unprovable")
        self.assertIsNone(v["reach"])
        self.assertIsNone(v["checks"]["g_goes_through_function"])
        self.assertTrue(v["checks"]["d_fails_on_mutant"])
        self.assertIn("not a verdict on the test", " ".join(v["reasons"]))

    def test_const_evaluation_failure_is_a_compile_error_not_a_kill(self):
        v = self.run_it("twice", TWICE_KILL)
        self.assertFalse(v["accepted"])
        self.assertEqual(v["status"], "rejected")
        self.assertEqual(v["stage"], "d_fails_on_mutant")
        self.assertIn("did not compile", " ".join(v["reasons"]))

    def test_plain_fn_keeps_the_probe_method(self):
        v = self.run_it("cap", CAP_KILL)
        self.assertTrue(v["accepted"], v)
        self.assertEqual(v["reach"], "probe")
        self.assertNotIn("probe_build_and_run", v["seconds"])

    def test_preflight(self):
        kw = dict(timeout=120, target_dir=self.target)
        self.assertEqual(accept.reach_preflight(fixture.const_task("cap"), self.proj, **kw),
                         {"const_fn": False, "reach": "probe"})
        self.assertEqual(accept.reach_preflight(fixture.const_task("is_big"), self.proj, **kw),
                         {"const_fn": True, "reach": "const_fn_demoted_probe"})
        self.assertEqual(accept.reach_preflight(fixture.const_task("scale"), self.proj, **kw),
                         {"const_fn": True, "reach": "unprovable"})

    def test_project_is_restored(self):
        before = self.lib()
        for fn, src in (("is_big", CONST_KILL), ("scale", SCALE_KILL)):
            self.run_it(fn, src)
        self.assertEqual(self.lib(), before)


if __name__ == "__main__":
    unittest.main()
