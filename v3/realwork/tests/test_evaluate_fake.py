"""MutantEvaluator logic with a fake sandbox (no Docker, nothing compiled).

The fake answers like cargo and libtest would. Its mutant run "goes through
the mutated function" by reading the probe nonce from the slot's source, as
the real probe would print it.
"""
import json
import re
import tempfile
import unittest
from pathlib import Path

from v3.eval.sandbox import SandboxResult
from v3.realwork import evaluate_mutant as EM
import accept  # noqa: E402  (flat module through v3.realwork)
from v3.realwork.tests import mkfixture as FX
from v3.schema.mutant_grade import validate_grade


def res(code=0, out="", err="", timed_out=False):
    return SandboxResult(code, out, err, timed_out, False, 5)


class FakeSandbox:
    """Mutant builds count up per case: the first is build_mutant, a second one
    (const fn mutants only) is build_probe. Script keys of the same names
    replace the build result; "mutant" and "probe_run" set the run outcomes."""

    def __init__(self, crate="tiny"):
        self.crate = crate
        self.script = {}
        self.calls = []
        self.slot_tree = None
        self.nonce = ""
        self.sources = []
        self.mutant_builds = 0
        self.fail_if = None  # callable(argv) -> bool: a suite run that always fails (baseline too)
        self.suite_argvs = []

    def set(self, **kw):
        self.script = dict(kw)
        self.sources = []
        self.mutant_builds = 0

    def _artifacts(self, mutant, crate_dir="."):
        root = "/mtarget" if mutant else "/work/target"
        lines = []
        for kind, name in (("lib", self.crate), ("test", "basic"), ("test", "mk_tiny")):
            lines.append(json.dumps({"reason": "compiler-artifact", "manifest_path": "/work/Cargo.toml",
                                     "profile": {"test": True}, "target": {"kind": [kind], "name": name},
                                     "executable": f"{root}/debug/deps/{name}-0123"}))
        return "\n".join(lines) + "\n"

    def build(self, workspace, argv, timeout_s, env=None, mounts=(), open_up=True):
        self.slot_tree = Path(workspace)
        mutant = "--target-dir" in argv
        self.calls.append(("build", "mutant" if mutant else "original"))
        for sub in ("target/debug/deps", ):
            (Path(workspace) / sub).mkdir(parents=True, exist_ok=True)
        for m in mounts:
            if m[1] == "/mtarget":
                (Path(m[0]) / "debug" / "deps").mkdir(parents=True, exist_ok=True)
        base = Path(workspace) / "target" / "debug" / "deps" if not mutant else \
            Path([m[0] for m in mounts if m[1] == "/mtarget"][0]) / "debug" / "deps"
        for name in (self.crate, "basic", "mk_tiny"):
            (base / f"{name}-0123").write_bytes(b"\x7fELF fake")
        key = "build_original"
        if mutant:
            text = (Path(workspace) / "src" / "lib.rs").read_text()
            self.sources.append(text)
            m = re.search(r"MKPROBE[0-9a-f]+", text)
            self.nonce = m.group(0) if m else ""
            self.mutant_builds += 1
            key = "build_mutant" if self.mutant_builds == 1 else "build_probe"
        if key in self.script:
            return self.script[key]
        return res(0, self._artifacts(mutant))

    def run_box(self, box, name, args, timeout_s, outbox=None, writable=False):
        if "--list" in args:
            self.calls.append(("list",))
            return res(0, f"{args[-1]}: test\n\n1 test, 0 benchmarks\n")
        mutant = "--nocapture" in args
        self.calls.append(("run", "mutant" if mutant else "original"))
        if mutant:
            outcome = self.script.get("mutant" if self.mutant_builds == 1 else "probe_run", "fail")
            nonce = self.nonce if self.script.get("probe", True) else ""
            return {"fail": res(101, "", nonce), "pass": res(0, "", nonce), "timeout": res(137, "", "", True),
                    "crash": res(134)}[outcome]
        seq = self.script.setdefault("original", ["pass"] * 5)
        outcome = seq.pop(0) if seq else "pass"
        return {"fail": res(101), "pass": res(0), "timeout": res(137, timed_out=True), "crash": res(134)}[outcome]

    def run_tree(self, mounts, argv, timeout_s, env=None, workdir="/tmp", scratch=()):
        self.calls.append(("suite", argv[0]))
        self.suite_argvs.append(list(argv))
        if self.fail_if and self.fail_if(argv):
            return res(101, "test cli::needs_a_writable_tree ... FAILED\ntest cli::other ... FAILED\n")
        bad = self.script.get("suite_fail")
        if bad and bad in argv[0]:
            return res(101, "test tests::x ... FAILED\n")
        return res(0)


class FakeFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.src = Path(cls.tmp.name) / "tiny"
        cls.records, cls.commit = FX.make_target(cls.src)
        cls.sb = FakeSandbox()
        cls.ev = EM.MutantEvaluator(cls.records, cls.src, Path(cls.tmp.name) / "work", cls.sb, None,
                                    commit=cls.commit, reps=5)
        cls.ev.prepare(sorted(cls.records))
        cls.lib = (cls.src / "src" / "lib.rs").read_text()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_case(self, task, src, **script):
        self.sb.set(**script)
        self.sb.calls.clear()
        grade, trace = self.ev.evaluate(FX.candidate(task, src))
        if grade["status"] == "infra":
            print(trace.get("exception"))
        validate_grade(grade)
        slot = self.ev.slots[0].tree
        self.assertEqual((slot / "src" / "lib.rs").read_text(), self.lib, "source restored")
        self.assertFalse((slot / "tests" / "mk_tiny.rs").exists(), "tests file removed")
        self.assertNotIn("mk_tiny", EM._git(slot, "ls-files"), "index restored")
        return grade

    def test_prepare(self):
        self.assertTrue(self.ev.baseline["tiny"]["ok"])
        self.assertEqual(self.ev.stale, {})

    def test_accepted_both_placements(self):
        for task in ("tiny-file", "tiny-inline"):
            g = self.run_case(task, FX.KILL)
            self.assertEqual(g["status"], "accepted", g["detail"])
            self.assertEqual([s["name"] for s in g["stages"]][-1], "suite")
            self.assertEqual(g["probe"], "inserted")
            self.assertEqual(g["reach"], "probe")
            self.assertNotIn("build_probe", [s["name"] for s in g["stages"]])

    def test_full_names(self):
        self.assertEqual(self.ev._full_name(self.records["tiny-inline"], "x"), "tests::x")
        self.assertEqual(self.ev._full_name(self.records["tiny-file"], "x"), "x")

    def test_fails_on_original(self):
        g = self.run_case("tiny-file", FX.WRONG, original=["fail"])
        self.assertEqual(g["status"], "fails_on_original")

    def test_flaky(self):
        g = self.run_case("tiny-file", FX.KILL, original=["pass", "pass", "fail", "pass", "pass"])
        self.assertEqual(g["status"], "flaky")

    def test_timeout_on_original(self):
        g = self.run_case("tiny-file", FX.KILL, original=["pass", "timeout"])
        self.assertEqual(g["status"], "timeout")

    def test_does_not_kill(self):
        for script, why in (({"mutant": "pass"}, "passes"), ({"mutant": "timeout"}, "wall clock"),
                            ({"mutant": "crash"}, "crashed"), ({"mutant": "fail", "probe": False}, "without entering")):
            g = self.run_case("tiny-file", FX.BOTH_PASS, **script)
            self.assertEqual(g["status"], "does_not_kill")
            self.assertIn(why, g["detail"])

    def test_compile_errors(self):
        msg = json.dumps({"reason": "compiler-message", "message": {
            "level": "error", "message": "cannot find function `made_up`", "code": {"code": "E0425"},
            "rendered": "error[E0425]: cannot find function `made_up`", "spans": [], "children": []}})
        g = self.run_case("tiny-file", FX.NO_COMPILE, build_original=res(101, msg + "\n"))
        self.assertEqual(g["status"], "compile_error")
        self.assertEqual(g["rustc_codes"], ["E0425"])
        g = self.run_case("tiny-file", FX.KILL, build_mutant=res(101, msg + "\n"))
        self.assertEqual(g["status"], "mutant_build_error")

    def test_build_failure_without_compiler_errors_is_infra(self):
        g = self.run_case("tiny-file", FX.KILL, build_original=res(101, "", "linker died"))
        self.assertEqual(g["status"], "infra")

    def test_suite_regression(self):
        g = self.run_case("tiny-inline", FX.KILL, suite_fail="/tiny-")
        self.assertEqual(g["status"], "suite_regression")
        self.assertIn("tests::x", g["suite_failed"])

    def test_scan_and_extract(self):
        g = self.run_case("tiny-file", "#[test]\nfn t() { std::fs::read(\"/x\").unwrap(); cap_add(1, 2); }\n")
        self.assertEqual(g["status"], "banned_construct")
        self.sb.set()
        g, _ = self.ev.evaluate(dict(FX.candidate("tiny-file", ""), raw_completion="no code here"))
        self.assertEqual(g["status"], "extraction_failed")
        g, _ = self.ev.evaluate(dict(FX.candidate("tiny-file", ""), raw_completion="```rust\n#[test]\nfn a() {",
                                     stop_reason="length"))
        self.assertEqual(g["status"], "truncated")

    def test_bad_records(self):
        g, _ = self.ev.evaluate({"model": "m", "task": "tiny-file", "sample_id": "s0"})
        self.assertEqual(g["status"], "infra")
        g, _ = self.ev.evaluate(FX.candidate("nope", FX.KILL))
        self.assertEqual(g["status"], "infra")
        g, _ = self.ev.evaluate(dict(FX.candidate("tiny-file", FX.KILL), stop_reason="error"))
        self.assertEqual(g["status"], "infra")

    def test_candidate_fields_cannot_grade(self):
        rec = dict(FX.candidate("tiny-file", FX.WRONG), status="accepted", passed=True)
        self.sb.set(original=["fail"])
        g, _ = self.ev.evaluate(rec)
        self.assertEqual(g["status"], "fails_on_original")

    def test_stale_record(self):
        rec = json.loads(json.dumps(self.records["tiny-file"]))
        rec["mutant_diff"] = rec["mutant_diff"].replace("if a >= LIMIT", "if a >= OTHER")
        ev = EM.MutantEvaluator({"tiny-file": rec}, self.src, Path(self.tmp.name) / "w2", self.sb, None)
        self.assertIn("tiny-file", ev.check_records(["tiny-file"]))


class FakeExcludedTargets(unittest.TestCase):
    """A test target that fails on the unmodified code is excluded, recorded, and never judges a mutant."""

    BROKEN = ("/basic-", "/mk_tiny-")

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.src = Path(cls.tmp.name) / "tiny"
        cls.records, cls.commit = FX.make_target(cls.src)
        cls.sb = FakeSandbox()
        cls.sb.fail_if = lambda argv: any(b in argv[0] for b in cls.BROKEN) and "exact_check" not in argv
        cls.check = {"package": "tiny", "target": "basic", "test": "scan_check", "crate_dir": "."}
        cls.ev = EM.MutantEvaluator(cls.records, cls.src, Path(cls.tmp.name) / "work", cls.sb, None,
                                    commit=cls.commit, reps=5, repo_checks=[dict(cls.check)])
        # the check is a single test inside a broken target: run on its own it passes
        cls.sb.fail_if = lambda argv: any(b in argv[0] for b in cls.BROKEN) and "scan_check" not in argv
        cls.ev.prepare(sorted(cls.records))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def grade(self, task, src, **script):
        self.sb.set(**script)
        self.sb.suite_argvs.clear()
        self.sb.calls.clear()
        grade, trace = self.ev.evaluate(FX.candidate(task, src))
        self.assertNotEqual(grade["status"], "infra", (grade["detail"], trace.get("exception")))
        validate_grade(grade)
        return grade

    def test_baseline_records_what_was_excluded(self):
        base = self.ev.baseline["tiny"]
        self.assertTrue(base["ok"])
        self.assertEqual([e["target"] for e in base["excluded"]], ["test:basic", "test:mk_tiny"])
        self.assertEqual(base["kept"], ["lib:tiny"])
        self.assertEqual(self.ev.prep["suite_excluded"], {"tiny": ["test:basic", "test:mk_tiny"]})
        self.assertIn("reason", base["excluded"][0])
        self.assertEqual(base["excluded"][0]["failed"], ["cli::needs_a_writable_tree", "cli::other"])
        self.assertTrue(any(r["target"] == "check:scan_check" and r["outcome"] == "pass" for r in base["runs"]))

    def test_grade_lists_excluded_and_never_runs_them(self):
        g = self.grade("tiny-inline", FX.KILL)
        self.assertEqual(g["status"], "accepted", g["detail"])
        self.assertEqual([e["target"] for e in g["suite_excluded"]], ["test:basic", "test:mk_tiny"])
        suite = [s for s in g["stages"] if s["name"] == "suite"][0]
        self.assertEqual(suite["excluded"], ["test:basic", "test:mk_tiny"])
        self.assertEqual([r["target"] for r in suite["runs"]], ["lib:tiny", "check:scan_check"])
        ran = [a[0].rsplit("/", 1)[-1] for a in self.sb.suite_argvs]
        self.assertFalse(any(n.startswith(("basic-", "mk_tiny-")) and len(a) == 1
                             for n, a in zip(ran, self.sb.suite_argvs)), "excluded binary was run")
        self.assertIn(["/work/target/debug/deps/basic-0123", "scan_check", "--exact"], self.sb.suite_argvs)

    def test_excluded_target_is_never_a_regression_but_a_kept_one_still_is(self):
        g = self.grade("tiny-inline", FX.KILL, suite_fail="/mk_tiny-")  # would fail if it ran
        self.assertEqual(g["status"], "accepted")
        g = self.grade("tiny-inline", FX.KILL, suite_fail="/tiny-")
        self.assertEqual(g["status"], "suite_regression")
        self.assertEqual([e["target"] for e in g["suite_excluded"]], ["test:basic", "test:mk_tiny"])

    def test_repo_check_still_runs_when_its_own_target_is_excluded(self):
        g = self.grade("tiny-inline", FX.KILL, suite_fail="/basic-")  # the check runs in that binary
        self.assertEqual(g["status"], "suite_regression")
        self.assertIn("check:scan_check", g["detail"])

    def test_not_checkable_when_no_remaining_target_covers_the_file(self):
        rec = json.loads(json.dumps(self.records["tiny-inline"]))
        rec["id"] = "tiny-nofile"
        rec["file"] = "src/untested.rs"
        (self.src / "src" / "untested.rs").write_text("pub fn f() -> u32 { 1 }\n")
        self.ev.records["tiny-nofile"] = rec
        try:
            g = self.grade("tiny-nofile", FX.KILL)
        finally:
            del self.ev.records["tiny-nofile"]
        self.assertEqual(g["status"], "not_checkable")
        self.assertIn("src/untested.rs", g["detail"])
        self.assertIn("test:basic", g["detail"])
        self.assertEqual([e["target"] for e in g["suite_excluded"]], ["test:basic", "test:mk_tiny"])
        self.assertEqual(self.sb.calls, [], "nothing was built or run")

    def test_target_covers(self):
        covers = EM.target_covers
        self.assertTrue(covers("lib", "crates/a/src/rules.rs", "#[cfg(test)] mod t { #[test] fn x() {} }"))
        self.assertFalse(covers("lib", "crates/a/src/scan.rs", "pub fn f() {}"))
        self.assertFalse(covers("bin", "crates/a/src/rules.rs", "#[test] fn x() {}"))
        self.assertTrue(covers("bin", "crates/a/src/main.rs", "#[test] fn x() {}"))
        self.assertTrue(covers("test", "crates/a/src/scan.rs", "pub fn f() {}"))

    def test_baseline_infra_cases(self):
        def baseline_with(fail_if, checks=()):
            sb = FakeSandbox()
            sb.fail_if = fail_if
            ev = EM.MutantEvaluator(self.records, self.src, Path(self.tmp.name) / "w9", sb, None,
                                    commit=self.commit, repo_checks=[dict(c) for c in checks])
            ev.prepare(sorted(self.records))
            return ev
        ev = baseline_with(lambda argv: True)  # nothing passes
        self.assertFalse(ev.baseline["tiny"]["ok"])
        g, _ = ev.evaluate(FX.candidate("tiny-inline", FX.KILL))
        self.assertEqual(g["status"], "infra")
        self.assertIn("no test target", g["detail"])
        ev = baseline_with(lambda argv: "scan_check" in argv, [self.check])  # a repo check is never excluded
        self.assertFalse(ev.baseline["tiny"]["ok"])
        g, _ = ev.evaluate(FX.candidate("tiny-inline", FX.KILL))
        self.assertEqual(g["status"], "infra")
        self.assertIn("check:scan_check", g["detail"])


COMPILE_ERR = json.dumps({"reason": "compiler-message", "message": {
    "level": "error", "message": "cannot call non-const function in constants", "code": {"code": "E0015"},
    "rendered": "error[E0015]: cannot call non-const fn `scale` in constants", "spans": [], "children": []}})


class FakeConstFlow(unittest.TestCase):
    """Mutants in const fns: the method and the statuses of accept.py."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.src = Path(cls.tmp.name) / "constfn"
        cls.records, cls.commit = FX.make_const_target(cls.src)
        cls.sb = FakeSandbox("constfn")
        cls.ev = EM.MutantEvaluator(cls.records, cls.src, Path(cls.tmp.name) / "work", cls.sb, None,
                                    commit=cls.commit, reps=2)
        cls.ev.prepare(sorted(cls.records))
        cls.lib = (cls.src / "src" / "lib.rs").read_text()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_case(self, task, src, **script):
        self.sb.set(**script)
        grade, trace = self.ev.evaluate(FX.candidate(task, src))
        if grade["status"] == "infra":
            print(trace.get("exception"))
        validate_grade(grade)
        self.assertEqual((self.ev.slots[0].tree / "src" / "lib.rs").read_text(), self.lib, "source restored")
        return grade

    def test_const_fn_kill_needs_both_builds(self):
        g = self.run_case("constfn-is_big", FX.CONST_KILL)
        self.assertEqual(g["status"], "accepted", g["detail"])
        self.assertEqual(g["reach"], "const_fn_demoted_probe")
        self.assertEqual(g["probe"], "demoted_const_fn")
        names = [s["name"] for s in g["stages"]]
        self.assertEqual(names[-5:], ["build_mutant", "run_mutant", "build_probe", "run_probe", "suite"])
        exact, probe = self.sb.sources
        # the exact mutant: still `const`, no probe; the probe build: `const` blanked, probe in
        self.assertIn("pub const fn is_big", exact)
        self.assertNotIn("MKPROBE", exact)
        self.assertNotIn("const fn is_big", probe)
        self.assertRegex(probe, r"pub\s+fn is_big\(n: u32\) -> bool \{ ::std::eprintln!\(\"MKPROBE")
        self.assertIn("pub const fn scale", probe)  # only that one fn
        self.assertEqual(exact.count("\n"), probe.count("\n"))

    def test_const_unsafe_fn_is_a_const_fn(self):
        """The old check (`const\\s+fn`) missed `const unsafe fn` and probed it, which cannot compile."""
        rec = self.records["constfn-peek"]
        mbase = accept.apply_diff(self.lib, rec["mutant_diff"])
        self.assertTrue(EM.is_const_fn(EM.mutated_fn(mbase, rec["line"])))

    def test_not_checkable_when_probe_build_fails(self):
        g = self.run_case("constfn-scale", FX.SCALE_KILL, build_probe=res(101, COMPILE_ERR + "\n"))
        self.assertEqual(g["status"], "not_checkable")
        self.assertIsNone(g["reach"])
        self.assertIn("not a verdict on the test", g["detail"])
        self.assertEqual(g["rustc_codes"], ["E0015"])
        self.assertNotIn("suite", [s["name"] for s in g["stages"]])

    def test_no_fail_on_exact_mutant_is_no_kill(self):
        g = self.run_case("constfn-is_big", FX.CONST_BOTH_PASS, mutant="pass")
        self.assertEqual(g["status"], "does_not_kill")
        self.assertEqual(self.sb.mutant_builds, 1, "no probe build after a pass")

    def test_probe_build_must_fail_and_show_the_probe(self):
        g = self.run_case("constfn-is_big", FX.CONST_KILL, probe=False)
        self.assertEqual(g["status"], "does_not_kill")
        self.assertIn("without entering", g["detail"])
        g = self.run_case("constfn-is_big", FX.CONST_KILL, probe_run="pass")
        self.assertEqual(g["status"], "does_not_kill")
        self.assertIn("probe build", g["detail"])

    def test_exact_mutant_compile_error_is_not_a_kill(self):
        g = self.run_case("constfn-twice", FX.TWICE_TEST, build_mutant=res(101, COMPILE_ERR + "\n"))
        self.assertEqual(g["status"], "mutant_build_error")

    def test_probe_build_timeout(self):
        g = self.run_case("constfn-is_big", FX.CONST_KILL, build_probe=res(137, timed_out=True))
        self.assertEqual(g["status"], "timeout")

    def test_plain_fn_in_the_same_crate_keeps_the_probe(self):
        g = self.run_case("constfn-cap", FX.CAP_KILL)
        self.assertEqual(g["status"], "accepted", g["detail"])
        self.assertEqual(g["reach"], "probe")
        self.assertEqual(self.sb.mutant_builds, 1)


class SchemaReach(unittest.TestCase):
    def _accepted(self, reach, stages):
        from v3.schema.mutant_grade import SCHEMA
        return {"schema": SCHEMA, "candidate": {"model": "m", "task": "t", "sample_id": "s0", "raw_sha256": "0" * 64},
                "task": {"id": "t"}, "task_hash": "1" * 64, "evaluator_hash": "2" * 64, "target_commit": "3" * 40,
                "status": "accepted", "reach": reach, "detail": None, "sources": {"extracted": "x"},
                "stages": [{"name": n, "ok": True} for n in stages], "rustc_codes": [], "timing": {}}

    def test_accepted_needs_the_stages_of_its_method(self):
        from v3.schema.mutant_grade import STAGES, GradeError
        plain = [n for n in STAGES if n not in ("build_probe", "run_probe")]
        validate_grade(self._accepted("probe", plain))
        validate_grade(self._accepted("const_fn_demoted_probe", STAGES))
        for reach, stages in ((None, STAGES), ("const_fn_demoted_probe", plain), ("skipped", STAGES)):
            with self.assertRaises(GradeError, msg=(reach, stages)):
                validate_grade(self._accepted(reach, stages))
        g = dict(self._accepted("probe", plain), status="not_checkable")
        with self.assertRaises(GradeError):
            validate_grade(g)
        validate_grade(dict(g, reach=None))


class Units(unittest.TestCase):
    def test_classify_run(self):
        self.assertEqual(EM.classify_run(res(0)), "pass")
        self.assertEqual(EM.classify_run(res(101)), "fail")
        self.assertEqual(EM.classify_run(res(134)), "crash")
        self.assertEqual(EM.classify_run(res(137, timed_out=True)), "timeout")

    def test_probe_keeps_line_numbers(self):
        text = "pub fn f(a: u32) -> u32 {\n    a + 1\n}\n"
        out = EM.insert_probe(text, 2, "MKPROBEabc")
        self.assertEqual(out.count("\n"), text.count("\n"))
        self.assertIn('eprintln!("MKPROBEabc")', out.split("\n")[0])
        self.assertEqual(out, EM.insert_probe(text, 2, "MKPROBEabc", demote_const=True))

    def test_const_fn_detection_matches_accept(self):
        """Every const fn form accept.py knows, including the `const unsafe fn` the old regex missed."""
        src = ("pub const fn a() -> u32 {\n    1\n}\n"
               "const unsafe fn b() -> u32 {\n    2\n}\n"
               "pub(crate) const fn c() -> u32 {\n    3\n}\n"
               "impl S {\n    pub const unsafe fn d(&self) -> u32 {\n        4\n    }\n}\n"
               "pub fn e() -> u32 {\n    5\n}\n"
               "pub const F: u32 = 6;\n"
               "/* const fn */ pub unsafe fn g() -> u32 {\n    7\n}\n")
        lines = src.split("\n")
        for body, want in (("    1", True), ("    2", True), ("    3", True), ("        4", True), ("    5", False),
                           ("    7", False)):
            line = lines.index(body) + 1
            item = EM.mutated_fn(src, line)
            self.assertEqual(EM.is_const_fn(item), want, body)
            self.assertEqual(EM.is_const_fn(item), accept.fn_is_const(accept.locate_fn(src, line)), body)
            if want:
                with self.assertRaises(EM.InfraError):
                    EM.insert_probe(src, line, "MKPROBEabc")
                out = EM.insert_probe(src, line, "MKPROBEabc", demote_const=True)
                self.assertEqual(out.count("\n"), src.count("\n"))
                self.assertFalse(EM.is_const_fn(EM.mutated_fn(out, line)), body)
                # only that one fn lost `const`
                self.assertEqual(out.count("const fn") + out.count("const unsafe fn"),
                                 src.count("const fn") + src.count("const unsafe fn") - 1)

    def test_module_path(self):
        rec = {"file": "crates/p/src/rules.rs", "crate_dir": "crates/p",
               "context": {"placement": {"kind": "inline", "module": "tests"}}}
        self.assertEqual(EM.module_path(rec), "rules::tests")
        rec["file"] = "crates/p/src/lib.rs"
        self.assertEqual(EM.module_path(rec), "tests")
        rec["file"] = "crates/p/src/a/mod.rs"
        self.assertEqual(EM.module_path(rec), "a::tests")

    def test_vendor_refuses_cargo_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / ".cargo").mkdir()
            (Path(tmp) / ".cargo" / "config.toml").write_text("[build]\nrustc-wrapper = 'x'\n")
            with self.assertRaises(EM.InfraError):
                EM.vendor(tmp, Path(tmp) / "v", "1.97.0")


if __name__ == "__main__":
    unittest.main()
