"""GGUF header reading and the memory guard with real KV sizes."""
import struct
import tempfile
import unittest
from pathlib import Path

from v3.gen import ggufmeta as G
from v3.gen import memory as M


def s(text):
    b = text.encode()
    return struct.pack("<Q", len(b)) + b


def kv(key, kind, payload):
    return s(key) + struct.pack("<I", kind) + payload


def gguf(arch="llama", layers=32, emb=4096, heads=32, kv_heads=32, extra=b"", n_extra=0):
    items = [kv("general.architecture", 8, s(arch)),
             kv("tokenizer.ggml.tokens", 9, struct.pack("<IQ", 8, 3) + s("a") + s("b") + s("c")),
             kv(f"{arch}.block_count", 4, struct.pack("<I", layers)),
             kv(f"{arch}.embedding_length", 4, struct.pack("<I", emb)),
             kv(f"{arch}.attention.head_count", 4, struct.pack("<I", heads))]
    if kv_heads is not None:
        items.append(kv(f"{arch}.attention.head_count_kv", 4, struct.pack("<I", kv_heads)))
    body = b"".join(items) + extra
    return b"GGUF" + struct.pack("<I", 3) + struct.pack("<QQ", 0, len(items) + n_extra) + body


class GgufTests(unittest.TestCase):
    def shape(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "m.gguf"
            p.write_bytes(data)
            return G.kv_shape_of_file(p)

    def test_full_width_model_matches_the_measured_runner_number(self):
        shape = self.shape(gguf())                         # 32 layers, 32 KV heads of 128
        self.assertEqual((shape["layers"], shape["kv_width_sum"]), (32, 32 * 4096))
        self.assertAlmostEqual(G.kv_gib(shape, 4 * 4096), 8.0, places=2)   # measured: 11.84 GiB resident with a 3.8 GiB file

    def test_grouped_attention_is_much_smaller(self):
        shape = self.shape(gguf(layers=36, emb=4096, heads=32, kv_heads=8))
        self.assertAlmostEqual(G.kv_gib(shape, 4 * 4096), 2.25, places=2)

    def test_missing_kv_heads_means_as_many_as_heads(self):
        self.assertEqual(self.shape(gguf(kv_heads=None))["kv_width_sum"], 32 * 4096)

    def test_per_layer_kv_heads_and_key_length(self):
        arr = kv("x.attention.head_count_kv", 9, struct.pack("<IQ", 4, 2) + struct.pack("<II", 4, 8))
        klen = kv("x.attention.key_length", 4, struct.pack("<I", 256))
        data = gguf(arch="x", layers=2, emb=2048, heads=8, kv_heads=None, extra=arr + klen, n_extra=2)
        self.assertEqual(self.shape(data)["kv_width_sum"], (4 + 8) * 256)

    def test_bad_files_give_none_and_never_raise(self):
        for data in (b"", b"NOPE" + b"\0" * 40, gguf()[:60], b"GGUF" + struct.pack("<I", 3) + struct.pack("<QQ", 0, 10 ** 9)):
            self.assertIsNone(self.shape(data))
        self.assertIsNone(G.kv_shape_of_file("/nonexistent/file.gguf"))


class GuardTests(unittest.TestCase):
    MEM = 16324084                                           # the arm64 runner

    def test_full_width_small_model_is_cut_to_fewer_slots(self):
        shape = {"arch": "llama", "layers": 32, "kv_width_sum": 32 * 4096}
        d = M.choose_slots(4083015904, self.MEM, 4, 4096, kv_shape=shape)
        self.assertEqual(d["kv"], "from model header")
        self.assertEqual(d["kv_gib_per_slot"], 2.0)
        self.assertEqual(d["tried"][0]["estimate_gib"], round(4083015904 / 2 ** 30 + 1.0 + 8.0, 3))
        self.assertTrue(d["fits"])                            # 12.8 of 14.4: it fits, with the cache off
        big = M.choose_slots(12728497888, self.MEM, 4, 4096, kv_shape=shape)
        self.assertLess(big["slots"], 4)                      # the same shape on a 12.7 GB file does not

    def test_without_the_header_the_old_guess_is_used_and_said(self):
        d = M.choose_slots(4083015904, self.MEM, 4, 4096)
        self.assertIn("flat guess", d["kv"])
        self.assertEqual(d["slots"], 4)


if __name__ == "__main__":
    unittest.main()
