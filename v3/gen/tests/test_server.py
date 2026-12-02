"""server.py against the fake llama-server: flags, health, cleanup."""
import os
import tempfile
import unittest
from pathlib import Path

from lab.lab_parsers import parse_help_flags
from v3.gen.server import LlamaServer, ServerError, http_json, plan_command
from v3.gen.tests.fake import make_bin, make_model

REPO = Path(__file__).resolve().parents[3]
HELP = (REPO / "lab" / "fixtures" / "help-llama-server.txt").read_text()


def gone(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    # A zombie still answers kill(0); check its state.
    try:
        return Path(f"/proc/{pid}/stat").read_text().split(")")[-1].split()[0] == "Z"
    except OSError:
        return True


class PlanTest(unittest.TestCase):
    def test_b12904_flags(self):
        argv, info = plan_command("llama-server", "m.gguf", HELP, 1234, "/tmp/x.log")
        joined = " ".join(argv)
        for part in ("--load-mode none", "--parallel 4", "--ctx-size 16384", "--threads 4",
                     "--reasoning off", "--reasoning-budget 0", "--no-webui", "--host 127.0.0.1",
                     "--port 1234", "--log-file /tmp/x.log", "--n-gpu-layers 0"):
            self.assertIn(part, joined)
        self.assertEqual(info["dropped"], [])
        flags = parse_help_flags(HELP)
        for tok in argv[1:]:
            if tok.startswith("-"):
                self.assertIn(tok, flags)

    def test_slot_ctx(self):
        argv, info = plan_command("s", "m", HELP, 1, "l", slots=2, slot_ctx=8192)
        self.assertEqual(info["ctx_total"], 16384)
        self.assertIn("--parallel", argv)

    def test_missing_optional_flags_are_dropped(self):
        lines = [ln for ln in HELP.splitlines() if "--load-mode" not in ln and "--reasoning-budget" not in ln]
        argv, info = plan_command("s", "m", "\n".join(lines), 1, "l")
        self.assertNotIn("--load-mode", argv)
        self.assertNotIn("-lm", argv)
        self.assertNotIn("--reasoning-budget", argv)
        self.assertIn("--load-mode", info["dropped"])

    def test_missing_port_refuses(self):
        lines = [ln for ln in HELP.splitlines() if not ln.startswith("--port")]
        with self.assertRaises(ServerError):
            plan_command("s", "m", "\n".join(lines), 1, "l")

    def test_choice_not_offered_is_dropped(self):
        text = HELP.replace("-rea,  --reasoning [on|off|auto]", "-rea,  --reasoning [on|auto]")
        argv, info = plan_command("s", "m", text, 1, "l")
        self.assertNotIn("--reasoning", argv)
        self.assertIn("--reasoning off", info["dropped"])


class LiveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.bindir = make_bin(self.root)
        self.model = make_model(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_start_health_and_kill(self):
        srv = LlamaServer(self.bindir / "llama-server", self.model, self.root / "logs", ready_timeout=30)
        with srv:
            pid = srv.proc.pid
            self.assertTrue(srv.info["ready"])
            self.assertEqual(http_json(srv.base_url + "/health")["status"], "ok")
            self.assertEqual(srv.info["n_ctx_log"].get("n_ctx_slot"), 4096)
            self.assertEqual(srv.info["build"]["build"], "12904")
            self.assertIn("--load-mode", srv.info["cmd"])
            self.assertTrue(srv.base_url.startswith("http://127.0.0.1:"))
        self.assertTrue(gone(pid))
        self.assertTrue((self.root / "logs" / "llama-server.help.txt").is_file())

    def test_waits_for_loading(self):
        env = dict(os.environ, FAKE_LOAD_DELAY="1.0")
        srv = LlamaServer(self.bindir / "llama-server", self.model, self.root / "logs", ready_timeout=30, env=env)
        with srv:
            self.assertGreaterEqual(srv.info["load_s"], 0.9)

    def test_missing_model(self):
        srv = LlamaServer(self.bindir / "llama-server", self.root / "nope.gguf", self.root / "logs")
        with self.assertRaises(ServerError):
            srv.start()

    def test_exit_during_load_is_reported(self):
        bindir = self.root / "bad-bin"
        bindir.mkdir()
        exe = bindir / "llama-server"
        help_file = REPO / "lab" / "fixtures" / "help-llama-server.txt"
        exe.write_text(f'#!/bin/sh\nif [ "$1" = "--help" ]; then cat "{help_file}"; exit 0; fi\n'
                       'echo "error: loading model failed" >&2\nexit 1\n')
        exe.chmod(0o755)
        srv = LlamaServer(exe, self.model, self.root / "logs", ready_timeout=30)
        with self.assertRaises(ServerError) as ctx:
            srv.start()
        self.assertIn("exited", str(ctx.exception))
        self.assertIn("loading model failed", str(ctx.exception))

    def test_restart_after_crash(self):
        srv = LlamaServer(self.bindir / "llama-server", self.model, self.root / "logs", ready_timeout=30)
        with srv:
            first = srv.proc.pid
            srv.proc.kill()
            srv.proc.wait()
            self.assertFalse(srv.alive())
            srv.restart()
            self.assertTrue(srv.alive())
            self.assertNotEqual(srv.proc.pid, first)
            self.assertEqual(srv.starts, 2)
            last = srv.proc.pid
        self.assertTrue(gone(last))


if __name__ == "__main__":
    unittest.main()
