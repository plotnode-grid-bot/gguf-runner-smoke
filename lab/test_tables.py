import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab_tables as T

MODELS = [{"id": "a", "repo": "o/a", "file": "a.gguf"},
          {"id": "b", "repo": "o/b", "file": "b.gguf"}]
POOL = [{"id": "c", "repo": "o/c", "file": "c.gguf"},
        {"id": "s", "repo": "o/s", "file": "s-00001-of-00002.gguf", "split": True}]


class Plan(unittest.TestCase):
    def test_default_models(self):
        p = T.plan_matrix("probe", "a", "", "", "x64", MODELS, POOL)
        self.assertEqual(p["matrix"]["include"], [{"id": "a", "repo": "o/a", "file": "a.gguf"}])
        self.assertEqual(p["label"], "ubuntu-26.04")
        self.assertEqual(p["arch"], "x64")
        self.assertEqual(p["experiments"], ["probe"])

    def test_arm64(self):
        p = T.plan_matrix("threads", "a,c", "", "", "arm64", MODELS, POOL)
        self.assertEqual(p["label"], "ubuntu-24.04-arm")
        self.assertEqual(p["arch"], "arm64")
        self.assertEqual([m["id"] for m in p["matrix"]["include"]], ["a", "c"])

    def test_x64_fallback_label(self):
        p = T.plan_matrix("probe", "a", "", "", "x64-24.04", MODELS, POOL)
        self.assertEqual((p["label"], p["arch"]), ("ubuntu-24.04", "x64"))

    def test_all_light_expands(self):
        p = T.plan_matrix("all-light", "a", "", "", "x64", MODELS, POOL)
        self.assertEqual(p["experiments"], ["probe", "threads", "determinism", "memory"])

    def test_whitespace_and_duplicates(self):
        p = T.plan_matrix("probe", " a , b ,a,", "", "", "x64", MODELS, POOL)
        self.assertEqual([m["id"] for m in p["matrix"]["include"]], ["a", "b"])

    def test_unknown_model(self):
        with self.assertRaises(ValueError):
            T.plan_matrix("probe", "zzz", "", "", "x64", MODELS, POOL)

    def test_split_model_refused(self):
        with self.assertRaises(ValueError):
            T.plan_matrix("probe", "s", "", "", "x64", MODELS, POOL)

    def test_empty_models(self):
        with self.assertRaises(ValueError):
            T.plan_matrix("probe", " , ", "", "", "x64", MODELS, POOL)

    def test_bad_experiment_and_runner(self):
        with self.assertRaises(ValueError):
            T.plan_matrix("nope", "a", "", "", "x64", MODELS, POOL)
        with self.assertRaises(ValueError):
            T.plan_matrix("probe", "a", "", "", "riscv", MODELS, POOL)

    def test_bigmodel_with_hf(self):
        p = T.plan_matrix("bigmodel", "ignored", "bartowski/Foo-GGUF", "Foo-Q4_K_M.gguf",
                          "x64", MODELS, POOL)
        inc = p["matrix"]["include"]
        self.assertEqual(len(inc), 1)
        self.assertTrue(inc[0]["id"].startswith("hf-"))
        self.assertEqual(inc[0]["repo"], "bartowski/Foo-GGUF")
        self.assertRegex(inc[0]["id"], r"^[a-z0-9-]+$")

    def test_bigmodel_by_id(self):
        p = T.plan_matrix("bigmodel", "b", "", "", "x64", MODELS, POOL)
        self.assertEqual(p["matrix"]["include"][0]["id"], "b")

    def test_hf_rejects_odd_input(self):
        for repo, f in (("a b/c", "x.gguf"), ("o/n;rm", "x.gguf"), ("o/n", "../x.gguf"),
                        ("o/n", "x.bin"), ("o/n", "x.gguf; echo")):
            with self.assertRaises(ValueError, msg=(repo, f)):
                T.plan_matrix("bigmodel", "a", repo, f, "x64", MODELS, POOL)

    def test_hf_ignored_for_other_experiments(self):
        p = T.plan_matrix("probe", "a", "o/n", "x.gguf", "x64", MODELS, POOL)
        self.assertEqual(p["matrix"]["include"][0]["id"], "a")


class Tables(unittest.TestCase):
    def test_fmt(self):
        self.assertEqual(T.fmt(None), "-")
        self.assertEqual(T.fmt(1.234), "1.23")
        self.assertEqual(T.fmt(True), "yes")
        self.assertEqual(T.fmt(5), "5")

    def test_threads_table(self):
        res = {"arms": {"t2": {"threads": 2, "ok": True, "pp_tps": 20.5, "tg_tps": 4.25},
                        "t1": {"threads": 1, "ok": True, "pp_tps": 11.0, "tg_tps": 2.5},
                        "t3": {"threads": 3, "ok": False, "oom": True},
                        "t4": {"name": "t4", "skipped": "flag not in this build"}}}
        t = T.threads_table(res).splitlines()
        self.assertEqual(t[2], "| 1 | 11.00 | 2.50 | ok |")
        self.assertEqual(t[3], "| 2 | 20.50 | 4.25 | ok |")
        self.assertIn("OOM", t[4])
        self.assertIn("skipped", t[5])

    def test_memory_table(self):
        gib = 1048576
        res = {"arms": {
            "default": {"ok": True, "peak_kb": {"VmHWM": 6 * gib, "RssAnon": gib,
                                                 "RssFile": 5 * gib, "RssShmem": 0},
                        "time_v": {"max_rss_kb": 6 * gib}, "n_ctx": {"effective": 2048},
                        "prompt_tps": 50.0, "gen_tps": 7.5},
            "kv": {"name": "kv", "skipped": "flag not in this build"},
            "ctx_2048": {"same_as": "default", "result": {"ok": True, "peak_kb": {"VmHWM": gib}}},
            "big": {"ok": False, "oom": True, "peak_kb": {"VmHWM": 15 * gib}}}}
        t = T.memory_table(res)
        self.assertIn("| default | ok | 6.00 | 1.00 | 5.00 | 0.00 | 6.00 | 2048 | 50.0 / 7.50 |", t)
        self.assertIn("| kv | skipped |", t)
        self.assertIn("ctx_2048 (= default)", t)
        self.assertIn("| big | OOM | 15.00 |", t)

    def test_batched_table_both_shapes(self):
        res = {"levels": {"1": {"ok": True, "total_tps": 10.0, "gen_tps": 8.0,
                                "peak_kb": {"VmHWM": 1048576}},
                          "4": {"ok": True, "total_gen_tps": 20.0, "peak_kb": {}}}}
        t = T.batched_table(res)
        self.assertIn("| 1 | 10.00 | 8.00 | 1.00 | ok |", t)
        self.assertIn("| 4 | 20.00 | 20.00 | - | ok |", t)

    def test_server_table(self):
        res = {"cold_cli": {"requests": [{"prompt_tokens_evaluated": 400}], "total_wall_s": 90.0,
                            "peak_kb": {"VmHWM": 1048576}},
               "server": {"requests": [{"prompt": "a.txt", "prompt_tokens_evaluated": 12,
                                        "cache_n": 388, "gen_tps": 7.0, "stop_type": "limit",
                                        "wall_s": 20.0}],
                          "total_wall_s": 20.0, "load_s": 5.0, "total_wall_incl_load_s": 25.0,
                          "peak_kb": {"VmHWM": 2097152}}}
        t = T.server_table(res)
        self.assertIn("cold llama-cli x1", t)
        self.assertIn("| 1 | a.txt | 400 | 12 | 388 | 7.00 | limit | 20.0 |", t)

    def test_determinism_text(self):
        res = {"comparison": {"pairs": {"a_vs_b": {"identical": False, "first_diff_offset": 7}},
                              "sha256": {"a": "0" * 64}}}
        t = T.determinism_text(res)
        self.assertIn("| a_vs_b | no | 7 |", t)

    def test_render_summary_error(self):
        doc = {"meta": {"model_id": "m", "machine": {}}, "experiment": "memory",
               "result": {"error": "model file not available"}}
        self.assertIn("error: model file not available", T.render_summary(doc))

    def test_render_summary_each_experiment_does_not_crash(self):
        for exp in ("threads", "memory", "determinism", "batched", "server", "probe", "bigmodel"):
            doc = {"meta": {"model_id": "m", "machine": {"arch": "x86_64", "nproc": 4,
                                                        "mem_total_kib": 16000000}},
                   "experiment": exp, "result": {}}
            self.assertIn("### " + exp, T.render_summary(doc))


if __name__ == "__main__":
    unittest.main()
