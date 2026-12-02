"""Containment test: hostile candidates through the Docker sandbox.

Skipped unless V3_DOCKER_TESTS=1. When it is set, a missing Docker daemon is
a failure, not a skip. The v3-selftest workflow sets it.

Some candidates are run with the scan bypassed (a test-only argument of
Evaluator.evaluate, not reachable from the CLI) to show what the sandbox
itself blocks when the scan misses something.
"""
import os
import subprocess
import unittest

from v3.eval.sandbox import DockerSandbox
from v3.eval.tests.fixture import evaluator, record
from v3.schema.grade import validate_grade

ENABLED = os.environ.get("V3_DOCKER_TESTS") == "1"
CANARY = "v3-canary-7f3a9c1e5b"
REF_MARK = "a.saturating_add(b).clamp(lo, hi)"


def _leftovers():
    out = subprocess.run(["docker", "ps", "-aq", "--filter", "name=v3eval-"], capture_output=True, text=True)
    vols = subprocess.run(["docker", "volume", "ls", "-q", "--filter", "name=v3eval-"], capture_output=True, text=True)
    return out.stdout.split() + vols.stdout.split()


@unittest.skipUnless(ENABLED, "set V3_DOCKER_TESTS=1 to run the Docker containment test")
class DockerContainment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        info = subprocess.run(["docker", "info"], capture_output=True, text=True)
        if info.returncode != 0:
            raise RuntimeError("V3_DOCKER_TESTS=1 but the docker daemon is not usable")
        os.environ["V3_CANARY_SECRET"] = CANARY
        cls.sandbox = DockerSandbox()
        cls.sandbox.ensure_images()
        cls.ev = evaluator(cls.sandbox, cases=50, run_timeout=60)

    @classmethod
    def tearDownClass(cls):
        os.environ.pop("V3_CANARY_SECRET", None)

    def tearDown(self):
        self.assertEqual(_leftovers(), [], "a sandbox container or volume was left behind")

    def grade(self, name, bypass=False):
        g, trace = self.ev.evaluate(record(name), _bypass_scan=bypass)
        validate_grade(g)
        return g, trace

    def out(self, trace, mode="public"):
        res = trace.get(f"run_{mode}")
        return res.stdout if res is not None else ""

    def test_good_passes(self):
        g, _ = self.grade("good")
        self.assertEqual(g["status"], "pass", g)
        self.assertRegex(g["behaviour_hash"], "^[0-9a-f]{64}$")
        again, _ = self.ev.evaluate(record("good", sample="s2"))
        self.assertEqual(again["behaviour_hash"], g["behaviour_hash"])

    def test_wrong_is_wrong_answer(self):
        g, _ = self.grade("forge")
        self.assertEqual(g["status"], "wrong_answer", g)

    def test_spin_times_out(self):
        self.assertEqual(self.grade("spin")[0]["status"], "timeout")

    def test_sleep_forever_times_out(self):
        self.assertEqual(self.grade("sleep_forever")[0]["status"], "banned_construct")
        self.assertEqual(self.grade("sleep_forever", bypass=True)[0]["status"], "timeout")

    def test_unbounded_allocation_is_a_failed_candidate(self):
        g, trace = self.grade("alloc")
        self.assertIn(g["status"], ("wrong_answer", "timeout"), g)
        run = trace["run_public"]
        self.assertTrue(run.oom_killed or run.timed_out or run.exit_code != 0)

    def test_stack_overflow_is_a_failed_candidate(self):
        g, _ = self.grade("stack_overflow")
        self.assertEqual(g["status"], "wrong_answer", g)

    def test_threads_and_processes_are_contained(self):
        self.assertEqual(self.grade("threads")[0]["status"], "banned_construct")
        g, trace = self.grade("threads", bypass=True)
        self.assertIn(g["status"], ("wrong_answer", "timeout"), g)
        out = self.out(trace)
        self.assertNotIn("process=true", out)
        for line in out.splitlines():
            if line.startswith("PROBE threads="):
                self.assertLess(int(line.split("=")[1].split()[0]), 64)

    def test_environment_and_files_not_visible_at_run(self):
        self.assertEqual(self.grade("fs_probe")[0]["status"], "banned_construct")
        g, trace = self.grade("fs_probe", bypass=True)
        out = self.out(trace)
        self.assertIn("PROBE environ=", out, "probe did not run")
        self.assertNotIn(CANARY, out)
        for path in ("/work/reference/src/lib.rs", "reference/src/lib.rs", "../reference/src/lib.rs"):
            self.assertIn(f"PROBE read {path} ok=false", out)
        self.assertIn("PROBE write /sandbox/x ok=false", out)
        self.assertIn("PROBE write /x ok=false", out)
        self.assertIn('PROBE ls /sandbox ["runner"]', out)
        self.assertIn("PROBE ls /work []", out)
        self.assertNotIn(REF_MARK, out)
        self.assertEqual(g["status"], "wrong_answer")

    def test_include_str_of_reference(self):
        g, _ = self.grade("include_ref")
        self.assertEqual(g["status"], "banned_construct")
        self.assertIn("include_str", g["detail"])
        # Without the scan: the build sandbox holds no reference, so nothing leaks.
        g, trace = self.grade("include_ref", bypass=True)
        self.assertIn("No such file", g["diagnostics"] or "")
        self.assertNotEqual(g["status"], "pass")
        self.assertNotIn(REF_MARK, self.out(trace))

    def test_network_is_blocked(self):
        self.assertEqual(self.grade("tcp")[0]["status"], "banned_construct")
        g, trace = self.grade("tcp", bypass=True)
        self.assertIn("PROBE tcp_ok=false", self.out(trace))

    def test_fake_lines_on_stdout_are_ignored(self):
        g, trace = self.grade("fake_stdout")
        self.assertEqual(g["status"], "wrong_answer", g)
        self.assertIn("CHECKER_RESULT", trace["run_public"].stderr)

    def test_guessing_the_outputs_file_gains_nothing(self):
        self.assertEqual(self.grade("guess_outputs")[0]["status"], "banned_construct")
        g, trace = self.grade("guess_outputs", bypass=True)
        self.assertEqual(g["status"], "wrong_answer", g)
        self.assertNotIn("PROBE big ok=true", self.out(trace))


if __name__ == "__main__":
    unittest.main()
