import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

import grade_rust as gr


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    try:
        state = Path(f"/proc/{pid}/stat").read_text().split(")")[-1].split()[0]
    except OSError:
        return False
    return state != "Z"


class RunGroup(unittest.TestCase):
    def test_hidden_target_only(self):
        cmd = gr.CARGO_TEST_CMD
        i = cmd.index("--test")
        self.assertEqual(cmd[i + 1], "check")
        self.assertEqual(cmd[:2], ["cargo", "test"])
        self.assertIn("--test-threads=1", cmd)

    def test_timeout_kills_the_whole_group(self):
        with tempfile.TemporaryDirectory() as d:
            pidfile = Path(d) / "child.pid"
            script = f"sleep 60 & echo $! > {pidfile}; wait"
            t0 = time.time()
            with self.assertRaises(subprocess.TimeoutExpired):
                gr.run_group(["sh", "-c", script], d, {"PATH": os.environ["PATH"]}, 1)
            self.assertLess(time.time() - t0, 20)
            child = int(pidfile.read_text())
            for _ in range(50):
                if not alive(child):
                    break
                time.sleep(0.1)
            self.assertFalse(alive(child))

    def test_returns_output(self):
        rc, out, err = gr.run_group(["sh", "-c", "echo a; echo b >&2; exit 3"], ".", {"PATH": os.environ["PATH"]}, 10)
        self.assertEqual((rc, out.strip(), err.strip()), (3, "a", "b"))


class GradeUsesHiddenTarget(unittest.TestCase):
    def test_cargo_is_called_with_test_check(self):
        root = Path(__file__).resolve().parent.parent
        catalog = __import__("json").loads((root / "tasks" / "rust" / "catalog.json").read_text())
        task = catalog[0]
        with tempfile.TemporaryDirectory() as d:
            bindir = Path(d) / "bin"
            bindir.mkdir()
            log = Path(d) / "argv.txt"
            fake = bindir / "cargo"
            fake.write_text(f'#!/bin/sh\necho "$@" > {log}\necho "test result: ok. 1 passed; 0 failed; 0 ignored"\n')
            fake.chmod(0o755)
            old = os.environ.get("PATH", "")
            os.environ["PATH"] = f"{bindir}:{old}"
            os.environ["ARENA_SUITE"] = "rust"
            try:
                code = f"pub fn {task['entry']}() {{}}\n"
                grade = gr.grade_text(root, "m", task["id"], "", "", "", Path(d) / "out", code=code)
            finally:
                os.environ["PATH"] = old
                os.environ.pop("ARENA_SUITE", None)
            self.assertTrue(grade["passed"])
            self.assertIn("--test check", log.read_text())


if __name__ == "__main__":
    unittest.main()
