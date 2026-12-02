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
        self.check("tiny-file", FX.KILL, "accepted")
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


if __name__ == "__main__":
    unittest.main()
