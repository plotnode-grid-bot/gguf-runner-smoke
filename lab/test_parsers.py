import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _testpath import fixture
import lab_parsers as P


class HelpFlags(unittest.TestCase):
    def setUp(self):
        self.cli = P.parse_help_flags(fixture("help-llama-cli.txt"))
        self.srv = P.parse_help_flags(fixture("help-llama-server.txt"))
        self.bench = P.parse_help_flags(fixture("help-llama-bench.txt"))
        self.bb = P.parse_help_flags(fixture("help-llama-batched-bench.txt"))

    def test_b12904_cli_flags(self):
        for f in ("--load-mode", "-lm", "--cache-ram", "-cram", "--ctx-checkpoints",
                  "-fit", "-ctk", "-ctv", "--reasoning", "--single-turn", "--simple-io",
                  "--no-display-prompt", "-sysf", "--log-file", "--perf", "-np"):
            self.assertIn(f, self.cli, f)

    def test_b12904_has_no_old_mmap_flags(self):
        for f in ("--no-mmap", "--mlock", "--mmap"):
            self.assertNotIn(f, self.cli, f)

    def test_description_lines_are_not_flags(self):
        # "- none: no special loading mode" and "-1 - no limit" are prose.
        self.assertNotIn("-", self.cli)
        self.assertNotIn("-1", self.cli)

    def test_server_flags(self):
        for f in ("--host", "--port", "--no-webui", "--cache-prompt", "-np", "--cache-ram"):
            self.assertIn(f, self.srv, f)

    def test_bench_flags(self):
        for f in ("-t", "--threads", "-p", "-n", "-r", "-o", "--load-mode", "-ngl"):
            self.assertIn(f, self.bench, f)

    def test_batched_flags(self):
        for f in ("-npp", "-ntg", "-npl", "--output-format", "-c"):
            self.assertIn(f, self.bb, f)

    def test_wide_gap_after_comma(self):
        text = "-lm,   --load-mode MODE      model loading mode\n"
        self.assertEqual(P.parse_help_flags(text), {"-lm", "--load-mode"})

    def test_indented_lines_ignored(self):
        text = "-a, --alpha N   thing\n                --beta   not an option\n"
        self.assertEqual(P.parse_help_flags(text), {"-a", "--alpha"})

    def test_pick_flag(self):
        self.assertEqual(P.pick_flag({"-b"}, "--bee", "-b"), "-b")
        self.assertIsNone(P.pick_flag({"-b"}, "--zed"))

    def test_choices_cli_layout(self):
        self.assertEqual(P.parse_help_choices(fixture("help-llama-cli.txt"), "--load-mode"),
                         ["auto", "none", "mmap", "mlock", "mmap+mlock", "dio"])

    def test_choices_bench_layout(self):
        self.assertEqual(P.parse_help_choices(fixture("help-llama-bench.txt"), "-lm"),
                         ["auto", "none", "mmap", "mlock", "mmap+mlock", "dio"])

    def test_choices_unknown_flag(self):
        self.assertEqual(P.parse_help_choices(fixture("help-llama-cli.txt"), "--nope"), [])

    def test_clean_help_drops_loader_lines(self):
        t = P.clean_help("load_backend: loaded CPU\nusage: x\n")
        self.assertEqual(t, "usage: x\n")


class ProcAndTime(unittest.TestCase):
    def test_proc_status(self):
        d = P.parse_proc_status(fixture("proc-status.txt"))
        self.assertEqual(d["VmHWM"], 5890124)
        self.assertEqual(d["RssFile"], 5099112)
        self.assertEqual(d["RssShmem"], 3000)
        self.assertEqual(d["VmSwap"], 0)
        self.assertNotIn("VmPeak", d)

    def test_peak_tracker(self):
        t = P.PeakTracker()
        t.update({"VmRSS": 10, "RssAnon": 5})
        t.update({"VmRSS": 7, "RssAnon": 9})
        t.update({})
        self.assertEqual(t.snapshot(), {"VmRSS": 10, "RssAnon": 9})
        self.assertEqual(t.samples, 2)
        t.reset()
        self.assertEqual(t.snapshot(), {})

    def test_time_v(self):
        d = P.parse_time_v(fixture("time-v.txt"))
        self.assertEqual(d["max_rss_kb"], 5895680)
        self.assertAlmostEqual(d["elapsed_s"], 67.55)
        self.assertEqual(d["exit_status"], 0)
        self.assertEqual(d["major_faults"], 12)

    def test_time_v_hours(self):
        d = P.parse_time_v("Elapsed (wall clock) time (h:mm:ss or m:ss): 1:02:03.5\n")
        self.assertAlmostEqual(d["elapsed_s"], 3723.5)

    def test_time_v_killed(self):
        d = P.parse_time_v(fixture("time-v-killed.txt"))
        self.assertEqual(d["signal"], 9)
        self.assertTrue(P.is_oom(0, None, d))

    def test_is_oom(self):
        self.assertTrue(P.is_oom(137))
        self.assertTrue(P.is_oom(-9))
        self.assertTrue(P.is_oom(1, signal=9))
        self.assertFalse(P.is_oom(1))
        self.assertFalse(P.is_oom(0))
        self.assertFalse(P.is_oom(-15, signal=15))

    def test_meminfo_and_lscpu(self):
        mi = P.parse_meminfo("MemTotal:       16379020 kB\nSwapTotal:             0 kB\n")
        self.assertEqual(mi["MemTotal"], 16379020)
        lay = P.parse_lscpu(fixture("lscpu.txt"))
        self.assertIn("cores_per_socket", lay)
        self.assertIn("threads_per_core", lay)
        self.assertTrue(lay["model_name"])

    def test_cpu_flags(self):
        self.assertIn("avx2", P.parse_cpu_flags("Flags:   fpu avx2 sse4_2\n"))
        self.assertIn("asimd", P.parse_cpu_flags("Features:  fp asimd sve\n"))
        self.assertEqual(P.parse_cpu_flags("nothing\n"), [])

    def test_build(self):
        b = P.parse_build(fixture("version.txt"))
        self.assertEqual(b["build"], "12904")
        self.assertEqual(b["commit"], "b7a59f3f5")
        self.assertEqual(P.parse_build("build 77"), {"build": "77"})


class CliOutput(unittest.TestCase):
    def test_perf_from_real_run(self):
        d = P.parse_cli_perf(fixture("cli-stdout.txt"), fixture("cli-stderr.txt"))
        self.assertEqual(d["prompt_tokens"], 52)
        self.assertEqual(d["gen_tokens"], 32)
        self.assertAlmostEqual(d["prompt_tps"], 10069.71)
        self.assertAlmostEqual(d["gen_tps"], 939.48)

    def test_perf_stdout_only(self):
        d = P.parse_cli_perf("x\n[ Prompt: 88.4 t/s | Generation: 7.6 t/s ]\n")
        self.assertEqual(d, {"prompt_tps": 88.4, "gen_tps": 7.6})

    def test_perf_eval_line_is_not_prompt_line(self):
        err = ("0.1 I slot print_timing: id  0 | task 0 | prompt eval time =  100.00 ms /    10 tokens"
               " (   10.00 ms per token,   100.00 tokens per second)\n"
               "0.2 I slot print_timing: id  0 | task 0 |        eval time = 2000.00 ms /    20 tokens"
               " (  100.00 ms per token,    10.00 tokens per second)\n")
        d = P.parse_cli_perf("", err)
        self.assertEqual((d["prompt_tokens"], d["gen_tokens"]), (10, 20))
        self.assertEqual((d["prompt_tps"], d["gen_tps"]), (100.0, 10.0))

    def test_n_ctx(self):
        d = P.parse_n_ctx(fixture("cli-stderr.txt"))
        self.assertEqual(d["n_ctx_slot"], 128)
        self.assertEqual(d["effective"], 128)
        self.assertEqual(d["n_slots"], 1)
        self.assertEqual(d["n_ctx_train"], 128)

    def test_n_ctx_classic_line(self):
        d = P.parse_n_ctx("llama_context: n_ctx = 4096\nllama_context: n_ctx_train = 32768\n")
        self.assertEqual(d["effective"], 4096)

    def test_n_ctx_empty(self):
        self.assertEqual(P.parse_n_ctx("nothing"), {})

    def test_extract_completion_single_line_prompt(self):
        text, how = P.extract_completion(fixture("cli-stdout.txt"), "Once upon a time\n")
        self.assertEqual(how, "prompt-echo")
        self.assertTrue(text.startswith("Suddenled"))
        self.assertNotIn("[ Prompt", text)
        self.assertNotIn("Exiting", text)

    def test_extract_completion_multiline_prompt(self):
        prompt = fixture("multiline-prompt.txt")
        text, how = P.extract_completion(fixture("cli-stdout-multiline.txt"), prompt)
        self.assertEqual(how, "prompt-echo")
        self.assertTrue(text.startswith("Ate the food"))
        self.assertNotIn("- a dog", text)

    def test_extract_completion_unknown_prompt(self):
        text, how = P.extract_completion(fixture("cli-stdout-multiline.txt"), "different")
        self.assertEqual(how, "first-line-dropped")
        self.assertIn("Ate the food", text)

    def test_extract_completion_no_marker(self):
        text, how = P.extract_completion("just text\n", "p")
        self.assertEqual((text, how), ("just text", "fallback-body"))

    def test_first_diff_offset(self):
        self.assertIsNone(P.first_diff_offset("abc", "abc"))
        self.assertEqual(P.first_diff_offset("abcd", "abxd"), 2)
        self.assertEqual(P.first_diff_offset("abc", "abcdef"), 3)
        self.assertEqual(P.first_diff_offset("", "x"), 0)

    def test_sha256_text(self):
        self.assertEqual(P.sha256_text("abc")[:8], "ba7816bf")


class BenchOutput(unittest.TestCase):
    def test_bench_json_real(self):
        rows = P.parse_bench_json(fixture("bench.json"))
        self.assertEqual(len(rows), 4)
        s = P.summarize_bench(rows)
        self.assertEqual(sorted(s), [1, 2])
        self.assertGreater(s[1]["pp_tps"], 0)
        self.assertGreater(s[1]["tg_tps"], 0)
        self.assertEqual(s[1]["pp_tokens"], 32)
        self.assertEqual(s[1]["tg_tokens"], 16)

    def test_bench_json_with_log_noise(self):
        text = "load_backend: loaded CPU\n" + fixture("bench.json") + "\ntrailing\n"
        self.assertEqual(len(P.parse_bench_json(text)), 4)

    def test_bench_json_bad(self):
        with self.assertRaises(ValueError):
            P.parse_bench_json("no json here")

    def test_bench_repo_rows(self):
        rows = [{"n_threads": 4, "n_prompt": 512, "n_gen": 0, "avg_ts": 43.94, "stddev_ts": 0.03},
                {"n_threads": 4, "n_prompt": 0, "n_gen": 128, "avg_ts": 8.1, "stddev_ts": 0.1}]
        s = P.summarize_bench(rows)
        self.assertEqual(s[4]["pp_tps"], 43.94)
        self.assertEqual(s[4]["tg_tps"], 8.1)

    def test_batched_jsonl(self):
        rows = P.parse_batched(fixture("batched.jsonl"))
        s = P.summarize_batched(rows)
        self.assertEqual(sorted(s), ["1", "2"])
        self.assertAlmostEqual(s["2"]["total_tps"], 4547.823242)
        self.assertAlmostEqual(s["2"]["gen_tps"], 1846.828735)

    def test_batched_md_matches_jsonl_levels(self):
        rows = P.parse_batched(fixture("batched.md"))
        s = P.summarize_batched(rows)
        self.assertEqual(sorted(s), ["1", "2"])
        self.assertAlmostEqual(s["1"]["total_tps"], 3630.59)
        self.assertEqual(s["2"]["n_kv"], 96)

    def test_batched_empty(self):
        self.assertEqual(P.parse_batched("nothing"), [])


class ServerOutput(unittest.TestCase):
    def test_cold_request(self):
        r = json.loads(fixture("server-completion-1.json"))
        s = P.summarize_completion(r)
        self.assertEqual(s["prompt_tokens_evaluated"], 14)
        self.assertEqual(s["cache_n"], 0)
        self.assertEqual(s["tokens_cached"], 29)
        self.assertEqual(s["predicted_n"], 16)
        self.assertEqual(s["stop_type"], "limit")
        self.assertTrue(s["stopped_limit"])
        self.assertGreater(s["gen_tps"], 0)

    def test_cached_request(self):
        r = json.loads(fixture("server-completion-2.json"))
        s = P.summarize_completion(r)
        self.assertEqual(s["prompt_tokens_evaluated"], 1)
        self.assertEqual(s["cache_n"], 13)
        self.assertEqual(s["tokens_evaluated"], 14)

    def test_old_style_fields(self):
        s = P.summarize_completion({"tokens_evaluated": 7, "tokens_predicted": 3,
                                    "stopped_limit": False, "stop_type": "eos"})
        self.assertEqual(s["prompt_tokens_evaluated"], 7)
        self.assertEqual(s["predicted_n"], 3)
        self.assertFalse(s["stopped_limit"])

    def test_missing_everything(self):
        s = P.summarize_completion({})
        self.assertIsNone(s["stopped_limit"])
        self.assertIsNone(s["prompt_tokens_evaluated"])


class ModelFiles(unittest.TestCase):
    def test_split_parts(self):
        self.assertEqual(P.split_parts("m-Q4.gguf"), ["m-Q4.gguf"])
        self.assertEqual(P.split_parts("big-00001-of-00003.gguf"),
                         ["big-00001-of-00003.gguf", "big-00002-of-00003.gguf",
                          "big-00003-of-00003.gguf"])

    def test_slug(self):
        self.assertEqual(P.slug("Owner/Name Q4"), "owner-name-q4")


if __name__ == "__main__":
    unittest.main()
