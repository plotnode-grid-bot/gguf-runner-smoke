"""Configuration overrides and ready-made messages (--messages) in generate.py."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from v3.gen import generate as G
from v3.gen import prompts as P
from v3.gen.tests.fake import RunningFake, make_tasks


def run_main(args):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return G.main(args)


class Overrides(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.out = self.root / "out"
        self.tasks = make_tasks(self.root, ["t_ok", "t_echo"])
        self.fake = RunningFake(self.root)

    def tearDown(self):
        self.fake.stop()
        self.tmp.cleanup()

    def common(self, tasks, model="qwen35-4b"):
        return ["--model", model, "--out", str(self.out), "--tasks", ",".join(tasks), "--tasks-dir",
                str(self.tasks), "--meta", str(self.root / "no-meta.json"), "--run-id", "9",
                "--server-url", self.fake.url]

    def summary(self, model="qwen35-4b"):
        return json.loads((self.out / "gen" / model / "generation.json").read_text())

    def test_sampler_override_and_config_id(self):
        rc = run_main(self.common(["t_ok"]) + ["--samples", "2", "--sampler-json", '{"temperature":0.3}',
                                              "--config-id", "qwen35-4b-cool"])
        self.assertEqual(rc, 0)
        s = self.summary()
        self.assertEqual(s["config_id"], "qwen35-4b-cool")
        self.assertEqual(s["settings"]["sampler"]["temperature"], 0.3)
        self.assertEqual(s["settings"]["sampler"]["top_k"], 20)  # the registry value stays
        self.assertEqual(s["settings"]["settings_source"], "registry+configuration")
        rec = json.loads((self.out / "candidates" / "qwen35-4b" / "t_ok" / "s1.json").read_text())
        self.assertEqual(rec["temperature"], 0.3)

    def test_bad_override_is_refused(self):
        with self.assertRaises(SystemExit):
            run_main(self.common(["t_ok"]) + ["--sampler-json", '{"temperature":0}'])
        with self.assertRaises(SystemExit):
            run_main(self.common(["t_ok"]) + ["--reasoning-json", '{"mode":"nope"}'])

    def test_repair_needs_messages(self):
        with self.assertRaises(SystemExit):
            run_main(self.common(["t_ok"]) + ["--protocol", P.REPAIR])

    def write_messages(self, tasks, protocol=P.REPAIR):
        path = self.root / "msgs.json"
        path.write_text(json.dumps({"schema": G.MESSAGES_SCHEMA, "protocol": protocol, "tasks": {
            t: [{"role": "system", "content": "sys"}, {"role": "user", "content": f"Fix {t}. Signature t_ok"}]
            for t in tasks}}))
        return path

    def test_messages_file_is_used(self):
        path = self.write_messages(["t_ok"])
        rc = run_main(self.common(["t_ok", "t_echo"]) + ["--samples", "2", "--protocol", P.REPAIR,
                                                        "--messages", str(path)])
        self.assertEqual(rc, 0)
        ok = json.loads((self.out / "candidates" / "qwen35-4b" / "t_ok" / "s0.json").read_text())
        self.assertEqual(ok["protocol"], P.REPAIR)
        self.assertEqual(ok["stop_reason"], "stop")
        prompt = (self.out / "gen" / "qwen35-4b" / "prompts" / "t_ok.txt").read_text()
        self.assertIn("Fix t_ok.", prompt)
        # A task with no messages in the file is an error record, never a silent fallback.
        echo = json.loads((self.out / "candidates" / "qwen35-4b" / "t_echo" / "s0.json").read_text())
        self.assertEqual(echo["stop_reason"], "error")
        self.assertIn("no messages for task t_echo", echo["generation"]["error"])
        self.assertRegex(self.summary()["messages_sha256"], "^[0-9a-f]{64}$")

    def test_messages_file_checks(self):
        with self.assertRaises(SystemExit):  # protocol differs
            run_main(self.common(["t_ok"]) + ["--protocol", P.REPAIR,
                                             "--messages", str(self.write_messages(["t_ok"], P.WHOLE_FN))])
        bad = self.root / "bad.json"
        bad.write_text(json.dumps({"schema": G.MESSAGES_SCHEMA, "protocol": P.REPAIR,
                                   "tasks": {"../x": [{"role": "user", "content": "x"}]}}))
        with self.assertRaises(SystemExit):
            run_main(self.common(["t_ok"]) + ["--protocol", P.REPAIR, "--messages", str(bad)])

    def test_system_line_is_added_to_external_messages(self):
        cfg = G.Config("m", P.REPAIR, dict(G.R.load()["defaults"], reasoning={"mode": "system_line",
                                                                               "value": "/no_think"}), "x")
        msgs = G.task_messages("t", {}, cfg, {"t": [{"role": "system", "content": "sys"},
                                                    {"role": "user", "content": "u"}]})
        self.assertTrue(msgs[0]["content"].endswith("/no_think"))


if __name__ == "__main__":
    unittest.main()
