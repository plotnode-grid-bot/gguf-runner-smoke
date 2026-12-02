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
from v3.realwork.tests import mkfixture as FX
from v3.schema.mutant_grade import validate_grade


def res(code=0, out="", err="", timed_out=False):
    return SandboxResult(code, out, err, timed_out, False, 5)


class FakeSandbox:
    def __init__(self):
        self.script = {}
        self.calls = []
        self.slot_tree = None
        self.nonce = ""

    def set(self, **kw):
        self.script = dict(kw)

    def _artifacts(self, mutant, crate_dir="."):
        root = "/mtarget" if mutant else "/work/target"
        lines = []
        for kind, name in (("lib", "tiny"), ("test", "basic"), ("test", "mk_tiny")):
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
        for name in ("tiny", "basic", "mk_tiny"):
            (base / f"{name}-0123").write_bytes(b"\x7fELF fake")
        if mutant:
            m = re.search(r"MKPROBE[0-9a-f]+", (Path(workspace) / "src" / "lib.rs").read_text())
            self.nonce = m.group(0) if m else ""
        key = "build_mutant" if mutant else "build_original"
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
            outcome = self.script.get("mutant", "fail")
            nonce = self.nonce if self.script.get("probe", True) else ""
            return {"fail": res(101, "", nonce), "pass": res(0, "", nonce), "timeout": res(137, "", "", True),
                    "crash": res(134)}[outcome]
        seq = self.script.setdefault("original", ["pass"] * 5)
        outcome = seq.pop(0) if seq else "pass"
        return {"fail": res(101), "pass": res(0), "timeout": res(137, timed_out=True), "crash": res(134)}[outcome]

    def run_tree(self, mounts, argv, timeout_s, env=None, workdir="/tmp"):
        self.calls.append(("suite", argv[0]))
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


class Units(unittest.TestCase):
    def test_classify_run(self):
        self.assertEqual(EM.classify_run(res(0)), "pass")
        self.assertEqual(EM.classify_run(res(101)), "fail")
        self.assertEqual(EM.classify_run(res(134)), "crash")
        self.assertEqual(EM.classify_run(res(137, timed_out=True)), "timeout")

    def test_probe_keeps_line_numbers(self):
        text = "pub fn f(a: u32) -> u32 {\n    a + 1\n}\n"
        out, ok = EM.insert_probe(text, 2, "MKPROBEabc")
        self.assertTrue(ok)
        self.assertEqual(out.count("\n"), text.count("\n"))
        self.assertIn('eprintln!("MKPROBEabc")', out.split("\n")[0])
        out, ok = EM.insert_probe("pub const fn g() -> u32 {\n    1\n}\n", 2, "MKPROBEabc")
        self.assertFalse(ok)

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
