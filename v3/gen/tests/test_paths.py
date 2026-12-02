"""Registry, memory guard, request paths (prefill, plain, chat, raw), n_cmpl and dry run."""
import contextlib
import copy
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from v3.eval.extract import extract
from v3.gen import generate as G
from v3.gen import memory as M
from v3.gen import plan
from v3.gen import prompts as P
from v3.gen import registry as R
from v3.gen.server import plan_command
from v3.gen.tests.fake import RunningFake, make_bin, make_model, make_tasks
from v3.gen.tests.test_prompts import real_replies, simulate_server, entry_of
from v3.schema.candidate import validate_candidate

REPO = Path(__file__).resolve().parents[3]
HELP = (REPO / "lab" / "fixtures" / "help-llama-server.txt").read_text()
GIB = 1024 ** 3


def run_main(args):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        rc = G.main(args)
    return rc, out.getvalue()


class RegistryTest(unittest.TestCase):
    def test_repo_registry(self):
        reg = R.load()
        ids = set(reg["models"])
        roster = {r["id"] for r in json.loads((REPO / "models.json").read_text())}
        self.assertTrue(roster <= ids)
        self.assertTrue({"gpt-oss-20b", "gemma4-26b-a4b", "gemma4-12b"} <= ids)
        oss = reg["models"]["gpt-oss-20b"]["settings"]
        self.assertEqual(oss["reasoning"], {"mode": "effort", "value": "low"})
        self.assertTrue(oss["jinja"])
        self.assertEqual(oss["prompt_path"], "chat")
        self.assertGreater(oss["n_predict"], 1024)
        self.assertEqual(oss["sampler"], {"temperature": 1.0, "top_p": 1.0, "top_k": 0, "min_p": 0.0})
        self.assertEqual(reg["models"]["qwen35-9b"]["settings"]["sampler"],
                         {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0.0})
        self.assertEqual(reg["models"]["gemma4-12b"]["settings"]["sampler"]["top_k"], 64)
        self.assertEqual(reg["models"]["gemma4-26b-a4b"]["settings"]["slots"], 2)
        for mid, row in reg["models"].items():
            self.assertRegex(row["sha256"], "^[0-9a-f]{64}$", mid)
            self.assertRegex(row["revision"], "^[0-9a-f]{40}$", mid)

    def test_roster_rows_match_the_frozen_file(self):
        reg = R.load()
        for row in json.loads((REPO / "models.json").read_text()):
            self.assertEqual((reg["models"][row["id"]]["repo"], reg["models"][row["id"]]["file"]),
                             (row["repo"], row["file"]))

    def test_unknown_ids_get_defaults(self):
        settings, source = R.settings_for("qwen25-coder-3b")
        self.assertEqual(source, "defaults")
        self.assertEqual(settings["prompt_path"], "prefill")

    def test_bad_settings_are_rejected(self):
        base = R.load()["defaults"]
        for change in ({"reasoning": {"mode": "maybe"}}, {"reasoning": {"mode": "effort", "value": None}},
                       {"slots": 3}, {"sampler": {"temperature": 0.0, "top_p": 1, "top_k": 1, "min_p": 0}},
                       {"sampler": {"temperature": 1.0}}, {"n_predict": 5000, "slot_ctx": 4096},
                       {"prompt_path": "telepathy"}):
            bad = R.merge(base, change)
            if "sampler" in change and len(change["sampler"]) == 1:
                bad["sampler"] = change["sampler"]
            with self.assertRaises(R.RegistryError, msg=str(change)):
                R.check_settings(bad, "x")

    def test_plan_accepts_registry_then_old_ids(self):
        p = plan.check("gpt-oss-20b,qwen35-9b,qwen25-coder-3b", "all", "4", "v3-whole-fn-1", "model",
                       runner="arm64")
        self.assertEqual(p["runner_label"], "ubuntu-24.04-arm")
        self.assertEqual(p["n_predict"], "model")
        with self.assertRaises(ValueError):
            plan.check("gpt-oss-20b", "all", "4", "v3-whole-fn-1", "model", runner="sparc")


class MemoryGuardTest(unittest.TestCase):
    MEM16 = 16077528  # MemTotal of the x64 runner in lab run 46940993968

    def test_gemma_26b_drops_to_two_slots(self):
        d = M.choose_slots(12728497888, self.MEM16, 4, 4096, overhead_gib=1.4, gib_per_2k=0.15)
        self.assertEqual(d["slots"], 2)
        self.assertTrue(d["fits"])
        self.assertEqual([t["slots"] for t in d["tried"]], [4, 2])
        self.assertIn("reduced", d["note"])

    def test_gpt_oss_keeps_four(self):
        d = M.choose_slots(11624759488, self.MEM16, 4, 4096)
        self.assertEqual((d["slots"], d["fits"]), (4, True))

    def test_nothing_fits(self):
        d = M.choose_slots(20 * GIB, self.MEM16, 4, 4096)
        self.assertEqual((d["slots"], d["fits"]), (1, False))
        self.assertEqual(len(d["tried"]), 3)

    def test_unknown_memory(self):
        self.assertEqual(M.choose_slots(GIB, None, 4, 4096)["slots"], 4)

    def test_estimate(self):
        self.assertAlmostEqual(M.estimate_gib(10 * GIB, 4, 4096), 10 + 0.5 + 0.4)
        self.assertEqual(M.mem_total_kib("MemTotal:       16366628 kB\nMemFree: 1 kB\n"), 16366628)


class ServerFlagsTest(unittest.TestCase):
    def test_effort_model_flags(self):
        argv, _ = plan_command("s", "m", HELP, 1, "l", reasoning_off=False, reasoning_budget=None, jinja=True)
        self.assertNotIn("--reasoning", argv)
        self.assertNotIn("--reasoning-budget", argv)
        self.assertIn("--jinja", argv)

    def test_default_flags(self):
        argv, _ = plan_command("s", "m", HELP, 1, "l")
        self.assertIn("--reasoning", argv)
        self.assertIn("--reasoning-budget", argv)
        self.assertNotIn("--jinja", argv)


class PlainStopRuleTest(unittest.TestCase):
    """Without a prefill, "\\n```\\n" must end the reply at the closing fence only."""

    def test_real_replies(self):
        checked = 0
        for name, reply in real_replies():
            entry = entry_of(reply)
            want = extract(reply, entry, "stop") if entry else None
            if not want or want.status != "ok":
                continue
            for prose in ("", "Here is the function:\n\n"):
                content, stop_type, word = simulate_server(prose + reply, P.stop_strings("plain"))
                raw, _, _ = G.compose(P.WHOLE_FN, {"entry": entry, "signature": ""}, content, stop_type, word,
                                      "plain")
                got = extract(raw, entry, "stop")
                self.assertEqual(got.status, "ok", name)
                self.assertEqual(got.source, want.source, name)
            checked += 1
        self.assertGreaterEqual(checked, 20)

    def test_chat_stops_hold_no_fence(self):
        self.assertEqual(P.stop_strings("chat", ["<|return|>"]), ("<|return|>",))
        self.assertIn(P.FENCE_STOP, P.stop_strings("prefill"))
        self.assertIn(P.PLAIN_FENCE_STOP, P.stop_strings("plain"))
        self.assertNotIn(P.FENCE_STOP, P.stop_strings("plain"))


class PathsWithFake(unittest.TestCase):
    TASKS = ["t_ok", "t_long"]

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.out = self.root / "out"
        self.tasks_dir = make_tasks(self.root, self.TASKS + ["t_fail"])
        self.fake = None

    def tearDown(self):
        if self.fake:
            self.fake.stop()
        self.tmp.cleanup()

    def start(self, template="chatml"):
        self.fake = RunningFake(self.root, env={"FAKE_TEMPLATE": template})
        return self.fake.url

    def gen(self, model, extra, tasks=None):
        args = ["--model", model, "--out", str(self.out), "--tasks", ",".join(tasks or self.TASKS),
                "--tasks-dir", str(self.tasks_dir), "--meta", str(self.root / "none.json"),
                "--server-url", self.fake.url] + list(extra)
        rc, _ = run_main(args)
        self.assertEqual(rc, 0)
        return json.loads((self.out / "gen" / model / "generation.json").read_text())

    def rec(self, model, task, sid):
        return json.loads((self.out / "candidates" / model / task / f"{sid}.json").read_text())

    def test_gpt_oss_chat_path(self):
        self.start("harmony")
        summary = self.gen("gpt-oss-20b", ["--samples", "2"], self.TASKS + ["t_fail"])
        ok = self.rec("gpt-oss-20b", "t_ok", "s0")
        validate_candidate(ok)
        self.assertEqual(ok["generation"]["path"], "chat")
        self.assertEqual(ok["raw_completion"], "```rust\npub fn t_ok(x: u32) -> u32 {\n    x\n}\n```")
        self.assertIn("fn scratch", ok["reasoning_text"])
        self.assertNotIn("scratch", ok["raw_completion"])
        self.assertEqual(ok["stop_reason"], "stop")
        self.assertEqual(extract(ok["raw_completion"], "t_ok", "stop").status, "ok")
        self.assertEqual(self.rec("gpt-oss-20b", "t_long", "s0")["stop_reason"], "length")
        self.assertEqual(self.rec("gpt-oss-20b", "t_fail", "s0")["stop_reason"], "error")
        s1 = self.rec("gpt-oss-20b", "t_ok", "s1")
        self.assertEqual((s1["temperature"], s1["seed"]), (1.0, 1001))
        bodies = self.fake.stats()["bodies"]
        self.assertTrue(all(b["reasoning_effort"] == "low" for b in bodies))
        self.assertTrue(all(b["max_tokens"] == 3072 for b in bodies))
        self.assertTrue(all(P.FENCE_STOP not in b["stop"] for b in bodies))
        self.assertTrue(all(b["repeat_penalty"] == 1.0 and b["dry_multiplier"] == 0 for b in bodies))
        self.assertEqual(sorted(b["temperature"] for b in bodies), [0.0, 0.0, 0.0, 1.0, 1.0, 1.0])
        self.assertEqual(summary["settings"]["reasoning"]["mode"], "effort")
        self.assertIn("gpt-oss-20b / v3-whole-fn-1 / chat / t1 p1 k0 m0", summary["configuration"])

    def test_harmony_template_switches_prefill_to_chat(self):
        self.start("harmony")
        summary = self.gen("m1", ["--samples", "1"])
        rec = self.rec("m1", "t_ok", "s0")
        self.assertEqual(rec["generation"]["path"], "chat")
        self.assertIn("harmony", rec["generation"]["notes"][0])
        self.assertEqual(summary["paths_used"], {"chat": 2})
        self.assertEqual(self.fake.stats()["templates"][0]["chat_template_kwargs"], {"enable_thinking": False})

    def test_no_template_falls_back_to_raw(self):
        self.start("none")
        self.gen("m1", ["--samples", "1"])
        rec = self.rec("m1", "t_ok", "s0")
        self.assertEqual(rec["generation"]["path"], "raw")
        self.assertIn("fell back to raw", rec["generation"]["notes"][0])
        self.assertTrue(rec["raw_completion"].startswith(P.PREFILL))
        self.assertTrue(rec["raw_completion"].endswith("\n```"))
        self.assertEqual(extract(rec["raw_completion"], "t_ok", "stop").status, "ok")

    def test_gemma_template_prefill_and_single_bos(self):
        self.start("gemma")
        self.gen("gemma4-12b", ["--samples", "2"])
        rec = self.rec("gemma4-12b", "t_ok", "s0")
        self.assertEqual(rec["generation"]["path"], "prefill")
        self.assertTrue(rec["generation"]["bos_deduped"])
        self.assertEqual(self.fake.stats()["double_bos"], 0)
        prompt = (self.out / "gen" / "gemma4-12b" / "prompts" / "t_ok.txt").read_text()
        self.assertTrue(prompt.endswith("<start_of_turn>model\n" + P.PREFILL))
        s1 = self.rec("gemma4-12b", "t_ok", "s1")
        self.assertEqual(s1["temperature"], 1.0)
        bodies = self.fake.stats()["bodies"]
        self.assertTrue(all(b["top_k"] == 64 and b["top_p"] == 0.95 for b in bodies))

    def test_plain_path(self):
        self.start()
        self.gen("m1", ["--samples", "1", "--prompt-path", "plain"])
        rec = self.rec("m1", "t_ok", "s0")
        self.assertEqual(rec["generation"]["path"], "plain")
        self.assertEqual(rec["generation"]["stopping_word"], P.PLAIN_FENCE_STOP)
        self.assertTrue(rec["raw_completion"].startswith("Here it is:\n```rust\n"))
        self.assertTrue(rec["raw_completion"].endswith("}\n```"))
        self.assertEqual(extract(rec["raw_completion"], "t_ok", "stop").status, "ok")

    def test_body_only_on_plain_and_chat(self):
        self.start()
        self.gen("m1", ["--samples", "1", "--prompt-path", "plain", "--protocol", P.BODY_ONLY])
        rec = self.rec("m1", "t_ok", "s0")
        self.assertEqual(rec["wrapped_completion"], rec["raw_completion"])  # the fake wrote a whole fn

    def test_n_cmpl(self):
        self.start()
        summary = self.gen("m1", ["--samples", "4", "--n-cmpl"])
        bodies = self.fake.stats()["bodies"]
        self.assertEqual(sorted(b.get("n_cmpl", 1) for b in bodies), [1, 1, 3, 3])
        grouped = [b for b in bodies if b.get("n_cmpl") == 3]
        self.assertTrue(all(b["seed"] == 1001 for b in grouped))
        for i, sid in enumerate(("s1", "s2", "s3")):
            rec = self.rec("m1", "t_ok", sid)
            self.assertEqual(rec["seed"], 1001 + i)
            self.assertEqual(rec["generation"]["n_cmpl"], {"index": i, "count": 3})
            self.assertEqual(rec["stop_reason"], "stop")
        self.assertEqual(summary["totals"]["requests"], 8)
        self.assertTrue(summary["settings"]["n_cmpl"])

    def test_n_cmpl_with_chat_sends_one_by_one(self):
        self.start("harmony")
        self.gen("gpt-oss-20b", ["--samples", "3", "--n-cmpl"], ["t_ok"])
        bodies = self.fake.stats()["bodies"]
        self.assertEqual(len(bodies), 3)
        self.assertTrue(all("n_cmpl" not in b for b in bodies))
        self.assertEqual([self.rec("gpt-oss-20b", "t_ok", s)["seed"] for s in ("s0", "s1", "s2")], [1, 1001, 1002])

    def test_dry_run_with_server(self):
        self.start("harmony")
        rc, out = run_main(["--model", "all", "--dry-run", "--out", str(self.out), "--tasks", "t_ok",
                            "--tasks-dir", str(self.tasks_dir), "--server-url", self.fake.url])
        self.assertEqual(rc, 0)
        report = json.loads(out)
        self.assertEqual(set(report), set(R.load()["models"]))
        self.assertTrue(all(r["paths"] == {"chat": 1} for r in report.values()))  # harmony template everywhere
        self.assertEqual(self.fake.stats()["requests"], 0)
        doc = json.loads((self.out / "dry-run" / "gpt-oss-20b" / "t_ok.json").read_text())
        self.assertEqual(doc["requests"][0]["reasoning_effort"], "low")
        self.assertTrue(doc["prompt_text"].endswith("<|start|>assistant"))


class DryRunOffline(unittest.TestCase):
    def test_all_registry_models_without_server(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            rc, text = run_main(["--model", "all", "--dry-run", "--out", str(out), "--tasks", "grid_walk"])
            self.assertEqual(rc, 0)
            report = json.loads(text)
            self.assertEqual(report["gpt-oss-20b"]["paths"], {"chat": 1})
            self.assertEqual(report["qwen35-9b"]["paths"], {"prefill": 1})
            doc = json.loads((out / "dry-run" / "qwen35-9b" / "grid_walk.json").read_text())
            self.assertEqual(doc["requests"][0]["temperature"], 0.0)
            self.assertEqual(doc["requests"][1]["temperature"], 0.7)
            self.assertEqual(doc["requests"][1]["top_k"], 20)
            self.assertIn(P.FENCE_STOP, doc["requests"][0]["stop"])
            self.assertTrue(doc["server_options"]["reasoning_off"])


class MemoryGuardInMain(unittest.TestCase):
    def test_guard_reduces_slots_and_is_recorded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = ["--model", "m1", "--out", str(root / "out"), "--tasks", "t_ok",
                    "--tasks-dir", str(make_tasks(root, ["t_ok"])), "--meta", str(root / "none.json"),
                    "--samples", "2", "--llama-bin", str(make_bin(root)), "--model-path", str(make_model(root)),
                    "--ready-timeout", "30", "--mem-total-kib", str(int(2.0 * 1024 ** 2))]
            rc, _ = run_main(args)
            self.assertEqual(rc, 0)
            summary = json.loads((root / "out" / "gen" / "m1" / "generation.json").read_text())
            self.assertEqual(summary["memory_guard"]["slots"], 2)
            self.assertEqual(summary["parallel"], 2)
            cmd = summary["server"]["cmd"]
            self.assertEqual(cmd[cmd.index("--parallel") + 1], "2")
            self.assertEqual(cmd[cmd.index("--ctx-size") + 1], str(2 * 4096))
            self.assertIn(summary["arch"], ("x86_64", "aarch64", "arm64", "AMD64"))


if __name__ == "__main__":
    unittest.main()
