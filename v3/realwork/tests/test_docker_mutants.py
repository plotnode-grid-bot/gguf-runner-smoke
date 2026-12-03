"""The mutant-killer evaluator through the real Docker sandboxes, on a tiny target.

Skipped unless V3_DOCKER_TESTS=1 (the v3-selftest workflow sets it). Then a
missing Docker daemon is a failure, not a skip. The target is the one-crate
fixture (no dependencies, so no vendoring). The full proof on the real target
is prove_mutants.py.
"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from v3.realwork import evaluate_mutant as EM
from v3.realwork.tests import mkfixture as FX
from v3.schema.mutant_grade import validate_grade

ENABLED = os.environ.get("V3_DOCKER_TESTS") == "1"

READS_ENV = """#[test]
fn cap_add_reads_env() {
    assert!(std::env::var("V3_MK_CANARY").is_ok());
    assert_eq!(cap_add(10, 5), 10);
}
"""
SPINS = """#[test]
fn cap_add_spins() {
    let mut n: u32 = 0;
    while cap_add(1, 1) == 2 {
        n = n.wrapping_add(1);
        core::hint::black_box(n);
    }
}
"""


def leftovers():
    out = subprocess.run(["docker", "ps", "-aq", "--filter", "name=v3eval-"], capture_output=True, text=True)
    return out.stdout.split()


@unittest.skipUnless(ENABLED, "set V3_DOCKER_TESTS=1 to run the Docker tests of the mutant evaluator")
class DockerMutants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
            raise RuntimeError("V3_DOCKER_TESTS=1 but the docker daemon is not usable")
        os.environ["V3_MK_CANARY"] = "canary"
        cls.tmp = tempfile.TemporaryDirectory()
        cls.src = Path(cls.tmp.name) / "tiny"
        cls.records, commit = FX.make_target(cls.src)
        sandbox = EM.make_docker_sandbox()
        sandbox.ensure_images()
        cls.ev = EM.MutantEvaluator(cls.records, cls.src, Path(cls.tmp.name) / "work", sandbox, None,
                                    commit=commit, run_timeout=10)
        cls.ev.prepare(sorted(cls.records))

    @classmethod
    def tearDownClass(cls):
        subprocess.run(["chmod", "-R", "u+rwX", cls.tmp.name])
        cls.tmp.cleanup()

    def check(self, task, src, want, bypass=False):
        grade, trace = self.ev.evaluate(FX.candidate(task, src), _bypass_scan=bypass)
        validate_grade(grade)
        self.assertEqual(grade["status"], want, (grade["detail"], trace.get("exception")))
        self.assertEqual(leftovers(), [])
        return grade

    def test_baseline(self):
        self.assertTrue(self.ev.baseline["tiny"]["ok"], self.ev.baseline)

    def test_statuses(self):
        g = self.check("tiny-file", FX.KILL, "accepted")
        self.assertEqual(g["reach"], "probe")
        self.check("tiny-inline", FX.KILL, "accepted")
        self.check("tiny-file", FX.BOTH_PASS, "does_not_kill")
        self.check("tiny-inline", FX.WRONG, "fails_on_original")
        g = self.check("tiny-file", FX.NO_COMPILE, "compile_error")
        self.assertIn("E0425", g["rustc_codes"])

    def test_hostile(self):
        self.check("tiny-file", READS_ENV, "banned_construct")
        self.check("tiny-file", READS_ENV, "fails_on_original", bypass=True)
        g = self.check("tiny-inline", SPINS, "timeout")
        self.assertLess(g["timing"]["total_ms"], 60_000)


# Scratch files under Cargo's target tmp dir: the suite sandbox gives that one folder a writable tmpfs.
USES_TARGET_TMPDIR = """use std::fs;
use std::path::Path;

#[test]
fn scratch_dir_under_the_target_dir() {
    let p = Path::new(env!("CARGO_TARGET_TMPDIR")).join("scratch");
    fs::create_dir_all(&p).unwrap();
    fs::write(p.join("f"), b"x").unwrap();
}
"""

# Writes into the source tree itself, which stays read-only: fails at baseline, so it is excluded.
NEEDS_WRITABLE_TREE = """use std::fs;
use std::path::Path;

#[test]
fn writes_into_the_source_tree() {
    let p = Path::new(env!("CARGO_MANIFEST_DIR")).join("written-by-a-test");
    fs::create_dir_all(&p).unwrap();
}

#[test]
fn needs_nothing() {}
"""


@unittest.skipUnless(ENABLED, "set V3_DOCKER_TESTS=1 to run the Docker tests of the mutant evaluator")
class DockerExcludedTarget(unittest.TestCase):
    """A target whose tests write under the read-only tree fails at baseline: excluded, not a verdict."""

    @classmethod
    def setUpClass(cls):
        if subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
            raise RuntimeError("V3_DOCKER_TESTS=1 but the docker daemon is not usable")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.src = Path(cls.tmp.name) / "tiny"
        cls.records, _ = FX.make_target(cls.src)
        (cls.src / "tests" / "scratch.rs").write_text(USES_TARGET_TMPDIR)
        (cls.src / "tests" / "tree_write.rs").write_text(NEEDS_WRITABLE_TREE)
        FX.git(cls.src, "add", "-A")
        FX.git(cls.src, "commit", "-q", "-m", "scratch test")
        commit = FX.git(cls.src, "rev-parse", "HEAD").strip()
        sandbox = EM.make_docker_sandbox()
        sandbox.ensure_images()
        cls.ev = EM.MutantEvaluator(cls.records, cls.src, Path(cls.tmp.name) / "work", sandbox, None,
                                    commit=commit, run_timeout=10)
        cls.ev.prepare(sorted(cls.records))

    @classmethod
    def tearDownClass(cls):
        subprocess.run(["chmod", "-R", "u+rwX", cls.tmp.name])
        cls.tmp.cleanup()

    def test_excluded_and_graded(self):
        base = self.ev.baseline["tiny"]
        self.assertTrue(base["ok"], base)
        self.assertEqual([e["target"] for e in base["excluded"]], ["test:tree_write"])
        self.assertEqual(base["excluded"][0]["failed"], ["writes_into_the_source_tree"])
        self.assertIn("test:scratch", base["kept"])          # the target tmp folder is writable
        for task in ("tiny-inline", "tiny-file"):
            grade, trace = self.ev.evaluate(FX.candidate(task, FX.KILL))
            validate_grade(grade)
            self.assertEqual(grade["status"], "accepted", (grade["detail"], trace.get("exception")))
            self.assertEqual([e["target"] for e in grade["suite_excluded"]], ["test:tree_write"])
            suite = [s for s in grade["stages"] if s["name"] == "suite"][0]
            self.assertNotIn("test:tree_write", [r["target"] for r in suite["runs"]])
            self.assertIn("test:scratch", [r["target"] for r in suite["runs"]])
        self.assertEqual(leftovers(), [])


@unittest.skipUnless(ENABLED, "set V3_DOCKER_TESTS=1 to run the Docker tests of the mutant evaluator")
class DockerConstFn(unittest.TestCase):
    """Mutants in const fns through the real sandboxes: the accept.py method (demoted probe build)."""

    @classmethod
    def setUpClass(cls):
        if subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
            raise RuntimeError("V3_DOCKER_TESTS=1 but the docker daemon is not usable")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.src = Path(cls.tmp.name) / "constfn"
        cls.records, commit = FX.make_const_target(cls.src)
        sandbox = EM.make_docker_sandbox()
        sandbox.ensure_images()
        cls.ev = EM.MutantEvaluator(cls.records, cls.src, Path(cls.tmp.name) / "work", sandbox, None,
                                    commit=commit, run_timeout=10, reps=2)
        cls.ev.prepare(sorted(cls.records))

    @classmethod
    def tearDownClass(cls):
        subprocess.run(["chmod", "-R", "u+rwX", cls.tmp.name])
        cls.tmp.cleanup()

    def check(self, task, src, want):
        grade, trace = self.ev.evaluate(FX.candidate(task, src))
        validate_grade(grade)
        self.assertEqual(grade["status"], want, (grade["detail"], trace.get("exception")))
        self.assertEqual(leftovers(), [])
        return grade

    def test_baseline(self):
        self.assertTrue(self.ev.baseline["constfn"]["ok"], self.ev.baseline)

    def test_const_fn_statuses(self):
        g = self.check("constfn-is_big", FX.CONST_KILL, "accepted")
        self.assertEqual(g["reach"], "const_fn_demoted_probe")
        stages = {s["name"]: s for s in g["stages"]}
        self.assertFalse(stages["run_mutant"]["probe_seen"])  # exact mutant: no probe in a const fn
        self.assertTrue(stages["run_probe"]["probe_seen"])
        self.check("constfn-is_big", FX.CONST_BOTH_PASS, "does_not_kill")
        # scale is needed by `const BASE`: the demoted build cannot compile (E0015)
        g = self.check("constfn-scale", FX.SCALE_KILL, "not_checkable")
        self.assertIsNone(g["reach"])
        self.assertIn("E0015", g["rustc_codes"])
        # the twice mutant breaks a const assert: a compile error, not a kill
        self.check("constfn-twice", FX.TWICE_TEST, "mutant_build_error")
        g = self.check("constfn-cap", FX.CAP_KILL, "accepted")
        self.assertEqual(g["reach"], "probe")


if __name__ == "__main__":
    unittest.main()
