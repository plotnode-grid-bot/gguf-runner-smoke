import os
import stat
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab_common as C


def py(code):
    return [sys.executable, "-c", code]


class Sampler(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_ok_run_has_peaks(self):
        code = "import time; x = bytearray(60*1024*1024); x[::4096] = b'a'*len(x[::4096]); time.sleep(1.0)"
        r = C.run_sampled(py(code), self.d, "ok", interval=0.1, timeout=30)
        self.assertTrue(r["ok"])
        self.assertEqual(r["exit_code"], 0)
        self.assertFalse(r["oom"])
        self.assertIsNone(r["error"])
        self.assertGreater(r["peak_kb"]["VmHWM"], 50 * 1024)
        self.assertGreaterEqual(r["peak_kb"]["VmHWM"], r["peak_kb"]["VmRSS"])
        self.assertIn("RssAnon", r["peak_kb"])
        self.assertGreaterEqual(r["samples"], 3)

    def test_nonzero_exit_is_recorded_not_raised(self):
        r = C.run_sampled(py("import sys; sys.stderr.write('boom\\n'); sys.exit(3)"),
                          self.d, "bad", interval=0.05, timeout=30)
        self.assertFalse(r["ok"])
        self.assertEqual(r["exit_code"], 3)
        self.assertFalse(r["oom"])
        self.assertIn("boom", r["error"])

    def test_kill_by_signal_9_is_oom_result(self):
        r = C.run_sampled(py("import os, signal; os.kill(os.getpid(), signal.SIGKILL)"),
                          self.d, "oom", interval=0.05, timeout=30)
        self.assertFalse(r["ok"])
        self.assertTrue(r["oom"])
        self.assertIsNone(r["error"])
        self.assertEqual(r["signal"], 9)

    def test_timeout_kills(self):
        t0 = time.monotonic()
        r = C.run_sampled(py("import time; time.sleep(60)"), self.d, "slow",
                          interval=0.05, timeout=1)
        self.assertLess(time.monotonic() - t0, 20)
        self.assertTrue(r["timed_out"])
        self.assertFalse(r["ok"])
        self.assertIn("timeout", r["error"])

    def test_missing_binary(self):
        r = C.run_sampled(["/no/such/binary"], self.d, "nobin", timeout=5)
        self.assertFalse(r["ok"])
        self.assertTrue(r["error"])

    def test_time_wrapper_and_tree_sampling(self):
        stub = os.path.join(self.d, "faketime")
        with open(stub, "w") as fh:
            fh.write("#!/bin/bash\nshift; shift; out=\"$1\"; shift\n\"$@\"; rc=$?\n"
                     "printf 'Maximum resident set size (kbytes): 777\\n"
                     "Exit status: %s\\n' $rc > \"$out\"\nexit $rc\n")
        os.chmod(stub, os.stat(stub).st_mode | stat.S_IXUSR)
        old = C.TIME_BIN
        C.TIME_BIN = stub
        try:
            code = "import time; x = bytearray(40*1024*1024); x[::4096] = b'a'*len(x[::4096]); time.sleep(0.8)"
            r = C.run_sampled(py(code), self.d, "wrapped", interval=0.1, timeout=30)
        finally:
            C.TIME_BIN = old
        self.assertTrue(r["ok"])
        self.assertEqual(r["time_v"]["max_rss_kb"], 777)
        # The wrapper is the root pid. The 40 MB child must still be seen.
        self.assertGreater(r["peak_kb"]["VmHWM"], 30 * 1024)

    def test_window_peaks_reset(self):
        sp = C.SampledProcess(py("import time; time.sleep(1.5)"),
                              os.path.join(self.d, "o"), os.path.join(self.d, "e"),
                              interval=0.05)
        try:
            time.sleep(0.4)
            w1 = sp.take_window()
            self.assertIn("VmRSS", w1)
            self.assertGreater(sp.total.samples, 0)
        finally:
            sp.kill()
            sp.wait(5)


class Misc(unittest.TestCase):
    def test_sha256_file(self):
        with tempfile.NamedTemporaryFile(delete=False) as fh:
            fh.write(b"abc")
        try:
            self.assertEqual(C.sha256_file(fh.name)[:8], "ba7816bf")
        finally:
            os.unlink(fh.name)

    def test_machine_info_fields(self):
        m = C.machine_info()
        for k in ("arch", "cpu_model", "nproc", "lscpu", "mem_total_kib"):
            self.assertIn(k, m)
        self.assertGreater(m["nproc"], 0)

    def test_sh_never_raises(self):
        rc, txt = C.sh("definitely-not-a-command-xyz")
        self.assertNotEqual(rc, 0)
        rc, txt = C.sh(["/no/such"])
        self.assertEqual(rc, 127)

    def test_read_text_missing(self):
        self.assertEqual(C.read_text("/no/such/file", "d"), "d")


if __name__ == "__main__":
    unittest.main()
