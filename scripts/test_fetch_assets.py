import json
import os
import shlex
import tempfile
import unittest
from pathlib import Path

import fetch_assets as fa
import machine_info as mi

HEAD = (
    "HTTP/2 302\r\nx-repo-commit: abc123\r\ncontent-length: 1200\r\n\r\n"
    "HTTP/2 200\r\ncontent-length: 5\r\n\r\n"
)


class Pins(unittest.TestCase):
    def test_match_mismatch_tofu(self):
        self.assertTrue(fa.check_pin("a", "a")[0])
        self.assertFalse(fa.check_pin("a", "b")[0])
        ok, note = fa.check_pin("deadbeef", "TOFU")
        self.assertTrue(ok)
        self.assertIn("deadbeef", note)

    def test_repo_pin_is_a_real_hash(self):
        pins = json.loads((Path(__file__).resolve().parent.parent / "pins.json").read_text())
        self.assertRegex(pins["llama_cpp"]["sha256"], r"^[0-9a-f]{64}$")


class Headers(unittest.TestCase):
    def test_commit_and_length(self):
        commit, length = fa.header_facts(HEAD)
        self.assertEqual(commit, "abc123")
        self.assertEqual(length, 5)  # the 302 body length is ignored

    def test_cap(self):
        self.assertEqual(fa.max_bytes({}), 11 * 1024 ** 3)
        self.assertEqual(fa.max_bytes({"MAX_GGUF_BYTES": "100"}), 100)
        self.assertTrue(fa.over_cap(101, False, 100))
        self.assertFalse(fa.over_cap(101, True, 100))
        self.assertFalse(fa.over_cap(None, False, 100))
        self.assertFalse(fa.over_cap(10 * 1024 ** 3, False, fa.max_bytes({})))


class Finish(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "m.gguf"
        self.path.write_bytes(b"hello")

    def tearDown(self):
        self.tmp.cleanup()

    def test_meta_without_lock(self):
        meta = fa.finish(self.path, HEAD, "main", "", "llamasha")
        self.assertEqual(meta["hf_commit"], "abc123")
        self.assertEqual(meta["gguf_sha256"], fa.sha256_file(self.path))
        self.assertEqual(meta["llama_tarball_sha256"], "llamasha")
        self.assertFalse(meta["locked"])

    def test_partial_file_rejected(self):
        self.path.write_bytes(b"hel")
        with self.assertRaises(SystemExit):
            fa.finish(self.path, HEAD, "main", "", None)

    def test_lock_mismatch_rejected_and_match_accepted(self):
        good = fa.sha256_file(self.path)
        meta = fa.finish(self.path, "", "rev1", good, None)
        self.assertTrue(meta["locked"])
        self.assertEqual(meta["hf_commit"], "rev1")
        with self.assertRaises(SystemExit):
            fa.finish(self.path, "", "rev1", "0" * 64, None)


class Plan(unittest.TestCase):
    def make_root(self, lock=None):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        root = Path(d.name)
        (root / "models.json").write_text(json.dumps([{"id": "m1", "repo": "o/r", "file": "weird name's.gguf"}]))
        if lock is not None:
            (root / "models.lock.json").write_text(json.dumps(lock))
        return root

    def test_env_is_shell_safe_and_main_without_lock(self):
        root = self.make_root()
        out = root / "model.env"
        vals = fa.plan("m1", root, out)
        self.assertEqual(vals["REVISION"], "main")
        parsed = dict(line.split("=", 1) for line in out.read_text().splitlines())
        self.assertEqual(shlex.split(parsed["FILE"])[0], "weird name's.gguf")

    def test_lock_sets_revision_and_sha(self):
        root = self.make_root({"m1": {"repo": "o/r", "file": "weird name's.gguf", "revision": "r9", "sha256": "ab"}})
        vals = fa.plan("m1", root, root / "model.env")
        self.assertEqual((vals["REVISION"], vals["EXPECT_SHA256"]), ("r9", "ab"))

    def test_lock_for_other_file_rejected(self):
        root = self.make_root({"m1": {"repo": "o/r", "file": "other.gguf", "revision": "r9", "sha256": "ab"}})
        with self.assertRaises(SystemExit):
            fa.plan("m1", root, root / "model.env")


class Arch(unittest.TestCase):
    ROOT = Path(__file__).resolve().parent.parent

    def test_pin_per_machine(self):
        x64 = fa.llama_pin(self.ROOT, "x86_64")
        arm = fa.llama_pin(self.ROOT, "aarch64")
        self.assertTrue(x64["url"].endswith("bin-ubuntu-x64.tar.gz"))
        self.assertTrue(arm["url"].endswith("bin-ubuntu-arm64.tar.gz"))
        self.assertRegex(arm["sha256"], r"^[0-9a-f]{64}$")
        self.assertNotEqual(x64["sha256"], arm["sha256"])
        self.assertEqual(fa.llama_pin(self.ROOT, "arm64"), arm)
        with self.assertRaises(SystemExit):
            fa.llama_pin(self.ROOT, "riscv64")

    def test_old_pin_is_unchanged_for_x64(self):
        pins = json.loads((self.ROOT / "pins.json").read_text())
        self.assertEqual(pins["llama_cpp"]["url"], fa.llama_pin(self.ROOT, "x86_64")["url"])
        self.assertEqual(pins["llama_cpp"]["sha256"], fa.llama_pin(self.ROOT, "x86_64")["sha256"])

    def test_x64_falls_back_to_old_pin(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "pins.json").write_text(json.dumps({"llama_cpp": {"url": "u", "sha256": "s"}}))
            self.assertEqual(fa.llama_pin(d, "x86_64")["url"], "u")


class Registry(unittest.TestCase):
    def make_root(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        root = Path(d.name)
        (root / "models.json").write_text(json.dumps([{"id": "m1", "repo": "o/r", "file": "a.gguf"}]))
        (root / "v3").mkdir()
        (root / "v3" / "models.json").write_text(json.dumps({"models": [
            {"id": "m1", "repo": "o/r", "file": "a.gguf", "revision": "c1", "sha256": "ff", "size_bytes": 10},
            {"id": "big", "repo": "o/b", "file": "b.gguf", "revision": "c2", "sha256": "ee",
             "size_bytes": 13 * 1024 ** 3}]}))
        return root

    def test_registry_row_wins_and_pins(self):
        root = self.make_root()
        vals = fa.plan("m1", root, root / "model.env")
        self.assertEqual((vals["REVISION"], vals["EXPECT_SHA256"]), ("c1", "ff"))
        self.assertNotIn("MAX_GGUF_BYTES", vals)

    def test_big_registry_model_raises_the_cap_to_its_size(self):
        root = self.make_root()
        old = os.environ.pop("MAX_GGUF_BYTES", None)
        try:
            vals = fa.plan("big", root, root / "model.env")
        finally:
            if old is not None:
                os.environ["MAX_GGUF_BYTES"] = old
        self.assertEqual(vals["MAX_GGUF_BYTES"], str(13 * 1024 ** 3))

    def test_repo_registry_is_readable(self):
        root = Path(__file__).resolve().parent.parent
        self.assertEqual(fa.model_row("gpt-oss-20b", root)["file"], "gpt-oss-20b-Q4_K_M.gguf")
        self.assertEqual(fa.model_row("qwen25-coder-3b", root)["id"], "qwen25-coder-3b")


class Machine(unittest.TestCase):
    def test_collect(self):
        cpuinfo = "model name\t: Test CPU\nflags\t\t: fpu avx2 avx512f amx_tile sse\n"
        info = mi.collect(
            env={"ImageOS": "ubuntu26", "ImageVersion": "20261122.9.1"},
            cpuinfo=cpuinfo,
            meminfo="MemTotal: 16000 kB\n",
            meta={"gguf_sha256": "x"},
            versions={"rustc": "rustc 1.99", "cargo": "cargo 1.99"},
            disk={"free_bytes": 1, "total_bytes": 2},
        )
        self.assertEqual(info["simd"], ["avx2", "avx512f", "amx_tile"])
        self.assertEqual(len(info["cpu_flags_sha256"]), 64)
        self.assertEqual(info["image_version"], "20261122.9.1")
        self.assertEqual(info["rustc"], "rustc 1.99")
        self.assertEqual(info["model_meta"], {"gguf_sha256": "x"})
        self.assertEqual(info["mem_kib"], 16000)
        self.assertEqual(info["cpu"], "Test CPU")


if __name__ == "__main__":
    unittest.main()
