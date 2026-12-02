"""generate.py end to end against the fake llama-server. No model, no grading."""
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from v3.eval.extract import extract
from v3.gen import generate as G
from v3.gen import prompts as P
from v3.gen.tests.fake import RunningFake, make_bin, make_model, make_tasks
from v3.schema.candidate import validate_candidate

TASKS = ["t_ok", "t_slow", "t_fail", "t_long", "t_echo", "t_marker"]


def run_main(args):
    with contextlib.redirect_stdout(io.StringIO()):
        return G.main(args)


def load(path):
    return json.loads(Path(path).read_text())


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.out = self.root / "out"

    def tearDown(self):
        self.tmp.cleanup()

    def record(self, model, task, sid):
        return load(self.out / "candidates" / model / task / f"{sid}.json")

    def gen_summary(self, model):
        return load(self.out / "gen" / model / "generation.json")

    def common(self, tasks, model="m1"):
        return ["--model", model, "--out", str(self.out), "--tasks", ",".join(tasks),
                "--tasks-dir", str(make_tasks(self.root, tasks)), "--meta", str(self.root / "no-meta.json"),
                "--run-id", "123"]


class WithRunningServer(Base):
    """Generation against an already running fake, so its stats can be read."""

    def setUp(self):
        super().setUp()
        self.fake = RunningFake(self.root)

    def tearDown(self):
        self.fake.stop()
        super().tearDown()

    def test_all_records_and_shapes(self):
        rc = run_main(self.common(TASKS) + ["--samples", "3", "--n-predict", "300", "--server-url", self.fake.url])
        self.assertEqual(rc, 0)
        files = sorted((self.out / "candidates" / "m1").rglob("*.json"))
        self.assertEqual(len(files), len(TASKS) * 3)
        for f in files:
            validate_candidate(load(f))

        ok = self.record("m1", "t_ok", "s0")
        self.assertEqual(ok["raw_completion"], "```rust\npub fn t_ok(x: u32) -> u32 {\n    x\n}\n```")
        self.assertEqual(ok["stop_reason"], "stop")
        self.assertEqual((ok["temperature"], ok["seed"]), (0.0, 1))
        self.assertEqual(ok["protocol"], P.WHOLE_FN)
        self.assertEqual(ok["run_id"], "123")
        self.assertEqual(ok["llama_build"], None)  # external server: no version facts
        self.assertRegex(ok["prompt_sha256"], "^[0-9a-f]{64}$")
        self.assertEqual(ok["tokens"]["generated"], len(ok["raw_completion"]) - len(P.PREFILL) - len(P.FENCE_STOP))
        self.assertEqual(ok["generation"]["stopping_word"], P.FENCE_STOP)
        self.assertTrue(ok["generation"]["bos_deduped"])
        self.assertEqual(extract(ok["raw_completion"], "t_ok", ok["stop_reason"]).status, "ok")
        s2 = self.record("m1", "t_ok", "s2")
        self.assertEqual((s2["temperature"], s2["seed"]), (0.7, 1002))
        self.assertNotEqual(s2["prompt_sha256"], ok["prompt_sha256"])

        fail = self.record("m1", "t_fail", "s1")
        self.assertEqual(fail["stop_reason"], "error")
        self.assertEqual(fail["raw_completion"], "")
        self.assertIn("HTTP 500", fail["generation"]["error"])

        long = self.record("m1", "t_long", "s0")
        self.assertEqual(long["stop_reason"], "length")
        self.assertEqual(extract(long["raw_completion"], "t_long", "length").status, "truncated")

        echo = self.record("m1", "t_echo", "s0")
        self.assertTrue(echo["generation"]["prefill_echo"])
        self.assertEqual(echo["raw_completion"].count("```rust"), 1)
        self.assertEqual(extract(echo["raw_completion"], "t_echo", "stop").status, "ok")

        marker = self.record("m1", "t_marker", "s0")
        self.assertEqual(marker["generation"]["stopping_word"], "<|im_end|>")
        self.assertNotIn("<|im_end|>", marker["raw_completion"])

        stats = self.fake.stats()
        self.assertEqual(stats["double_bos"], 0)
        self.assertEqual(stats["max_active"], 4)
        for body in stats["bodies"]:
            self.assertIn(P.FENCE_STOP, body["stop"])
            self.assertEqual(body["n_predict"], 300)
            self.assertTrue(body["cache_prompt"])

        summary = self.gen_summary("m1")
        self.assertEqual(summary["totals"]["requests"], len(TASKS) * 3)
        self.assertEqual(summary["totals"]["errors"], 3)  # t_fail, all samples
        later = [r for r in summary["per_request"] if r["sample_id"] != "s0" and r["task"] != "t_fail"]
        self.assertTrue(later and all(r["cache_n"] and r["cache_n"] > 0 for r in later),
                        "samples after s0 must find the prompt cached")
        self.assertTrue((self.out / "gen" / "m1" / "prompts" / "t_ok.txt").read_text().endswith(P.PREFILL))
        self.assertIn("No --stop-when-solved", summary["notes"][0])

    def test_timeout_is_an_error_record(self):
        rc = run_main(self.common(["t_hang", "t_ok"]) + ["--samples", "1", "--request-timeout", "1",
                                                        "--server-url", self.fake.url])
        self.assertEqual(rc, 0)
        hang = self.record("m1", "t_hang", "s0")
        self.assertEqual(hang["stop_reason"], "error")
        self.assertIn("timed out", hang["generation"]["error"].lower())
        self.assertEqual(self.record("m1", "t_ok", "s0")["stop_reason"], "stop")

    def test_deadline(self):
        rc = run_main(self.common(["t_ok"]) + ["--samples", "2", "--deadline-minutes", "0.0000001",
                                              "--server-url", self.fake.url])
        self.assertEqual(rc, 0)
        for sid in ("s0", "s1"):
            rec = self.record("m1", "t_ok", sid)
            self.assertEqual(rec["stop_reason"], "error")
            self.assertIn("deadline", rec["generation"]["error"])

    def test_body_only(self):
        rc = run_main(self.common(["t_ok"]) + ["--samples", "1", "--protocol", P.BODY_ONLY,
                                              "--server-url", self.fake.url])
        self.assertEqual(rc, 0)
        rec = self.record("m1", "t_ok", "s0")
        self.assertEqual(rec["protocol"], P.BODY_ONLY)
        # The fake writes a whole function, so nothing is wrapped twice.
        self.assertEqual(rec["wrapped_completion"], rec["raw_completion"])


class WithServerPy(Base):
    """generate.py starts and stops the fake through server.py."""

    def run_gen(self, tasks, extra=(), env=None):
        bindir = make_bin(self.root)
        model = make_model(self.root)
        args = self.common(tasks) + ["--samples", "2", "--llama-bin", str(bindir), "--model-path", str(model),
                                     "--ready-timeout", "30"] + list(extra)
        with mock.patch.dict(os.environ, env or {}):
            return run_main(args)

    def test_full_run(self):
        rc = self.run_gen(["t_ok", "t_slow"])
        self.assertEqual(rc, 0)
        summary = self.gen_summary("m1")
        self.assertTrue(summary["server"]["ready"])
        self.assertIn("--load-mode", summary["server"]["cmd"])
        self.assertEqual(summary["server"]["starts"], 1)
        self.assertEqual(summary["totals"]["requests"], 4)
        self.assertIsNone(summary["server_error"])
        rec = self.record("m1", "t_ok", "s0")
        self.assertEqual(rec["llama_build"], "b12904-b7a59f3f5")
        self.assertTrue((self.out / "gen" / "m1" / "logs" / "llama-server.log").is_file())
        self.assertEqual(rec["cpu"], summary["machine"]["cpu"] or None)

    def test_crash_restarts_once_and_retries(self):
        state = self.root / "state"
        state.mkdir()
        rc = self.run_gen(["t_crash", "t_ok"], env={"FAKE_STATE_DIR": str(state)})
        self.assertEqual(rc, 0)
        summary = self.gen_summary("m1")
        self.assertEqual(summary["server"]["starts"], 2)
        for task in ("t_crash", "t_ok"):
            for sid in ("s0", "s1"):
                self.assertEqual(self.record("m1", task, sid)["stop_reason"], "stop", (task, sid))

    def test_server_that_never_starts(self):
        bindir = make_bin(self.root)
        args = self.common(["t_ok"]) + ["--samples", "2", "--llama-bin", str(bindir),
                                        "--model-path", str(self.root / "missing.gguf")]
        rc = run_main(args)
        self.assertEqual(rc, 1)
        for sid in ("s0", "s1"):
            rec = self.record("m1", "t_ok", sid)
            self.assertEqual(rec["stop_reason"], "error")
            self.assertIn("down", rec["generation"]["error"])
        self.assertIn("missing", self.gen_summary("m1")["server_error"])


class SchedulerTest(unittest.TestCase):
    def test_dependency_holds_back(self):
        jobs, deps = G.job_order(["a"], G.sample_plan(2), 4)
        sched = G.Scheduler(jobs, deps)
        first = sched.next()
        self.assertEqual(first, ("a", 0, 1))
        import threading
        got = []
        th = threading.Thread(target=lambda: got.append(sched.next()))
        th.start()
        th.join(0.3)
        self.assertEqual(got, [])
        sched.finish(first)
        th.join(5)
        self.assertEqual(got, [("a", 1, 1)])
        self.assertIsNone(sched.next())


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(os.environ.get("V3_REAL_LLAMA_BIN") and os.environ.get("V3_REAL_GGUF"),
                     "set V3_REAL_LLAMA_BIN (dir with llama-server) and V3_REAL_GGUF (a small model)")
class RealServer(Base):
    """Optional: one short run against a real llama-server build."""

    def test_two_tasks(self):
        rc = run_main(["--model", "real", "--out", str(self.out), "--tasks", "accept_if_current,fnv1a64_hex",
                       "--samples", "2", "--n-predict", "128", "--llama-bin", os.environ["V3_REAL_LLAMA_BIN"],
                       "--model-path", os.environ["V3_REAL_GGUF"], "--meta", str(self.root / "none.json"),
                       "--request-timeout", "600"])
        self.assertEqual(rc, 0)
        summary = self.gen_summary("real")
        self.assertEqual(summary["totals"]["errors"], 0)
        self.assertEqual(summary["server"]["n_ctx_log"].get("n_ctx_slot"), 4096)
        for task in ("accept_if_current", "fnv1a64_hex"):
            rec = self.record("real", task, "s0")
            self.assertTrue(rec["raw_completion"].startswith(P.PREFILL))
            self.assertEqual(rec["generation"]["prompt_method"], "apply-template+tokens")
            self.assertIn(rec["stop_reason"], ("stop", "length"))
        later = [r for r in summary["per_request"] if r["sample_id"] == "s1"]
        self.assertTrue(all(r["cache_n"] for r in later))
