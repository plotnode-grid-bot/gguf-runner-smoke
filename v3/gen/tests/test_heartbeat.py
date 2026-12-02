"""Heartbeat lines and the server RAM cache flag."""
import tempfile
import unittest
from pathlib import Path

from v3.gen import heartbeat as H
from v3.gen import server as S

HELP = (Path(__file__).resolve().parents[3] / "lab" / "fixtures" / "help-llama-server.txt").read_text()


class HeartbeatTests(unittest.TestCase):
    def test_sample_reads_meminfo_and_process_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "meminfo").write_text("MemTotal:       16324084 kB\nMemAvailable:    1048576 kB\n"
                                          "SwapTotal:       3145728 kB\nSwapFree:        2097152 kB\n")
            (root / "77").mkdir()
            (root / "77" / "status").write_text("Name:\tllama-server\nVmHWM:\t 12582912 kB\nVmRSS:\t 10485760 kB\n"
                                                "VmSwap:\t  524288 kB\n")
            row = H.sample(77, tmp, meminfo=str(root / "meminfo"), proc_root=tmp)
            self.assertEqual((row["avail_gib"], row["swap_total_gib"], row["swap_free_gib"]), (1.0, 3.0, 2.0))
            self.assertEqual((row["rss_gib"], row["hwm_gib"], row["vmswap_gib"]), (10.0, 12.0, 0.5))

    def test_missing_process_does_not_raise(self):
        row = H.sample(999999999, ".")
        self.assertIsNone(row["rss_gib"])

    def test_lines_and_summary(self):
        lines = []
        hb = H.Heartbeat(lambda: None, lambda: 3, 10, every_s=0.05, out=lambda text, flush=False: lines.append(text))
        hb.start()
        hb.stop()
        self.assertGreaterEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith("hb t=0s done=3/10 avail="))
        s = hb.summary()
        self.assertEqual(s["beats"], len(lines))
        self.assertIn("min_avail_gib", s)

    def test_a_failing_callback_never_breaks_the_run(self):
        def boom():
            raise RuntimeError("x")
        hb = H.Heartbeat(boom, boom, 1, out=lambda text, flush=False: None)
        row = hb.beat()
        self.assertIsNone(row["done"])


class CacheRamTests(unittest.TestCase):
    def cmd(self, **kw):
        argv, info = S.plan_command("llama-server", "m.gguf", HELP, 1234, "log.txt", **kw)
        return argv, info

    def test_cache_is_off_by_default(self):
        argv, info = self.cmd()
        self.assertEqual(argv[argv.index("--cache-ram") + 1], "0")
        self.assertEqual(info["used"]["--cache-ram"], "0")

    def test_server_default_leaves_the_flag_out(self):
        argv, _ = self.cmd(cache_ram_mib=None)
        self.assertNotIn("--cache-ram", argv)

    def test_a_build_without_the_flag_records_it_as_dropped(self):
        help_text = "\n".join(l for l in HELP.splitlines() if "cache-ram" not in l)
        argv, info = self.cmd()
        argv2, info2 = S.plan_command("llama-server", "m.gguf", help_text, 1234, "log.txt")
        self.assertNotIn("--cache-ram", argv2)
        self.assertIn("--cache-ram", info2["dropped"])


if __name__ == "__main__":
    unittest.main()
