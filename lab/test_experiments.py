import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _testpath import fixture
import lab_experiments as E
import lab_parsers as P


class Gate(unittest.TestCase):
    def test_gate_picks_first_present_alias(self):
        argv, missing = E.gate({"-t", "--cache-ram"}, [(("--threads", "-t"), [4]),
                                                        (("--cache-ram",), [0])])
        self.assertEqual(argv, ["-t", "4", "--cache-ram", "0"])
        self.assertEqual(missing, [])

    def test_gate_reports_missing(self):
        argv, missing = E.gate({"-t"}, [(("-t",), [1]), (("--nope", "-n"), [2])])
        self.assertEqual(argv, ["-t", "1"])
        self.assertEqual(missing, ["--nope"])

    def test_values_become_strings(self):
        argv, _ = E.gate({"-c"}, [(("-c",), [2048])])
        self.assertEqual(argv, ["-c", "2048"])


class MemorySpecs(unittest.TestCase):
    def names(self, specs):
        return [s["name"] for s in specs]

    def test_b12904_cli(self):
        flags = P.parse_help_flags(fixture("help-llama-cli.txt"))
        specs = E.memory_arm_specs(flags, fixture("help-llama-cli.txt"))
        n = self.names(specs)
        self.assertEqual(n[0], "default")
        for want in ("load_mode_none", "load_mode_mmap", "load_mode_mlock",
                     "load_mode_mmap+mlock", "cache_ram_0", "ctx_checkpoints_0",
                     "ctx_2048", "ctx_4096", "ctx_8192", "fit_off", "kv_q8_0"):
            self.assertIn(want, n)
        self.assertNotIn("load_mode_auto", n)
        self.assertFalse([s for s in specs if "skipped" in s])
        by = {s["name"]: s for s in specs}
        self.assertEqual(by["ctx_8192"]["ctx"], 8192)
        self.assertEqual(by["ctx_2048"], {"name": "ctx_2048", "same_as": "default"})
        argv, missing = E.gate(flags, by["kv_q8_0"]["items"])
        self.assertEqual(missing, [])
        self.assertIn("q8_0", argv)
        argv, _ = E.gate(flags, by["cache_ram_0"]["items"])
        self.assertEqual(argv[-1], "0")
        self.assertTrue(argv[0].startswith("-"))

    def test_old_build_with_no_mmap(self):
        flags = {"--no-mmap", "--mlock", "-ctk", "-ctv"}
        specs = E.memory_arm_specs(flags, "")
        by = {s["name"]: s for s in specs}
        self.assertIn("load_no_mmap", by)
        self.assertIn("load_mlock", by)
        self.assertEqual(by["cache_ram_0"], {"name": "cache_ram_0", **E.SKIP})
        self.assertEqual(by["fit_off"], {"name": "fit_off", **E.SKIP})
        self.assertEqual(by["ctx_checkpoints_0"]["skipped"], "flag not in this build")

    def test_no_load_flags_at_all(self):
        specs = E.memory_arm_specs(set(), "")
        by = {s["name"]: s for s in specs}
        self.assertEqual(by["load_mode"]["skipped"], "flag not in this build")
        self.assertEqual(by["kv_q8_0"]["skipped"], "flag not in this build")

    def test_bigmodel_keeps_default_and_load_arms(self):
        flags = P.parse_help_flags(fixture("help-llama-cli.txt"))
        specs = E.bigmodel_arm_specs(E.memory_arm_specs(flags, fixture("help-llama-cli.txt")))
        n = self.names(specs)
        self.assertEqual(n[0], "default")
        self.assertTrue(all(x == "default" or x.startswith("load_") for x in n))
        self.assertIn("load_mode_mlock", n)


class Determinism(unittest.TestCase):
    def test_all_same(self):
        c = E.compare_runs({"t4_run1": "abc", "t4_run2": "abc", "t1_run1": "abc", "t1_run2": "abc"})
        for v in c["pairs"].values():
            self.assertTrue(v["identical"])
            self.assertIsNone(v["first_diff_offset"])
        self.assertEqual(len(set(c["sha256"].values())), 1)

    def test_thread_count_differs(self):
        c = E.compare_runs({"t4_run1": "abcdef", "t4_run2": "abcdef",
                            "t1_run1": "abcxef", "t1_run2": "abcxef"})
        self.assertTrue(c["pairs"]["t4_run1_vs_t4_run2"]["identical"])
        self.assertTrue(c["pairs"]["t1_run1_vs_t1_run2"]["identical"])
        cross = c["pairs"]["t4_run1_vs_t1_run1"]
        self.assertFalse(cross["identical"])
        self.assertEqual(cross["first_diff_offset"], 3)

    def test_missing_run_is_skipped(self):
        c = E.compare_runs({"t4_run1": "a", "t4_run2": "b"})
        self.assertEqual(list(c["pairs"]), ["t4_run1_vs_t4_run2"])
        self.assertEqual(c["pairs"]["t4_run1_vs_t4_run2"]["first_diff_offset"], 0)


class Misc(unittest.TestCase):
    def test_expand(self):
        self.assertEqual(E.expand("all-light"), ["probe", "threads", "determinism", "memory"])
        self.assertEqual(E.expand("server"), ["server"])

    def test_every_choice_has_a_function(self):
        for name in ("probe", "threads", "determinism", "memory", "batched", "server", "bigmodel"):
            self.assertIn(name, E.EXPERIMENTS)

    def test_wrap_arm_turns_exception_into_result(self):
        def boom():
            raise RuntimeError("bad")
        r = E.wrap_arm(boom)
        self.assertFalse(r["ok"])
        self.assertIn("RuntimeError", r["error"])

    def test_public_drops_private(self):
        self.assertEqual(E.public({"a": 1, "_stdout": "x"}), {"a": 1})

    def test_max_peaks(self):
        self.assertEqual(E.max_peaks([{"a": 1, "b": 5}, {"a": 3}, None]), {"a": 3, "b": 5})

    def test_task_prompt_files_missing_dir(self):
        self.assertEqual(E.task_prompt_files("/nonexistent-dir"), [])


if __name__ == "__main__":
    unittest.main()
