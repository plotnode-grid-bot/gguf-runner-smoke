"""Judge cache under concurrency: threads in one process and separate processes.

Regression test for "Text file busy" on the judge binary with --jobs 4.
"""
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from v3.eval.hashing import ROOT
from v3.eval.sandbox import LocalSandbox
from v3.eval.tests.fixture import evaluator, have_cargo, record

CHILD = """
import sys
from v3.eval.sandbox import LocalSandbox
from v3.eval.tests.fixture import evaluator, record
ev = evaluator(LocalSandbox(), cases=20, judge_cache=sys.argv[1])
g, _ = ev.evaluate(record("good", sample=sys.argv[2]))
print(g["status"])
"""


@unittest.skipUnless(have_cargo(), "cargo not installed")
class JudgeCacheStress(unittest.TestCase):
    def test_threads_from_empty_cache(self):
        for round_no in range(3):
            with self.subTest(round=round_no), tempfile.TemporaryDirectory() as cache:
                ev = evaluator(LocalSandbox(), cases=20, judge_cache=cache)
                recs = [record("good" if i % 2 == 0 else "forge", sample=f"s{i}") for i in range(8)]
                with ThreadPoolExecutor(max_workers=4) as pool:
                    grades = [g for g, _ in pool.map(ev.evaluate, recs)]
                statuses = [g["status"] for g in grades]
                self.assertEqual(statuses, ["pass", "wrong_answer"] * 4, [g["detail"] for g in grades])
                self.assertEqual(len(list(Path(cache).rglob("judge"))), 1)
                self.assertEqual(list(Path(cache).rglob("*.part")), [])

    def test_processes_share_one_build(self):
        with tempfile.TemporaryDirectory() as cache:
            procs = [subprocess.Popen([sys.executable, "-c", CHILD, cache, f"p{i}"], cwd=ROOT,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                     for i in range(3)]
            outs = [p.communicate(timeout=300) for p in procs]
            self.assertEqual([o[0].strip() for o in outs], ["pass"] * 3, [o[1][-500:] for o in outs])
            self.assertEqual(len(list(Path(cache).rglob("judge"))), 1)


if __name__ == "__main__":
    unittest.main()
