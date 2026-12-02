"""Configuration files, the loader and validator, and the starter library."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from v3.gen import generate as G
from v3.gen import registry as R
from v3.rounds import configs as C


def good(**kw):
    cfg = {"schema": C.SCHEMA, "id": "x-fresh", "model": "qwen35-4b", "protocol": "v3-whole-fn-1",
           "kind": "fresh", "samples": 4, "sampler": "model", "reasoning": "model", "n_predict": "model",
           "runner": "arm64", "note": ""}
    cfg.update(kw)
    return cfg


class Library(unittest.TestCase):
    def test_files_on_disk_are_the_starter_library(self):
        lib = C.starter()
        on_disk = C.load_all()
        self.assertEqual(sorted(lib), sorted(on_disk))
        for cid, cfg in lib.items():
            self.assertEqual(json.loads(C.dump(cfg)), on_disk[cid])

    def test_starter_shape(self):
        reg = R.load()
        lib = C.starter(reg)
        fresh = [c for c in lib.values() if c["kind"] == "fresh"]
        repair = [c for c in lib.values() if c["kind"] == "repair"]
        self.assertEqual(len(fresh), len(reg["models"]))
        self.assertTrue(all(c["samples"] == 4 for c in fresh))
        self.assertTrue(all(c["samples"] == 2 and c["protocol"] == "v3-repair-1" for c in repair))
        for c in repair:
            self.assertGreaterEqual(reg["models"][c["model"]]["params_total_b"], 8.0)
        small = [m for m, row in reg["models"].items() if not C.repair_eligible_model(row)]
        self.assertIn("qwen35-4b", small)
        self.assertNotIn("qwen35-4b-repair", lib)
        self.assertIn("qwen35-9b-repair", lib)


class Validate(unittest.TestCase):
    def test_good(self):
        self.assertEqual(C.validate(good())["id"], "x-fresh")
        C.validate(good(sampler={"temperature": 0.2}, n_predict=512, runner="x64"))
        C.validate(good(id="y", kind="repair", protocol="v3-repair-1", samples=2))

    def test_bad(self):
        cases = [good(schema="v0"), good(id="../x"), good(model="nope"), good(kind="other"),
                 good(protocol="v3-repair-1"), good(kind="repair"), good(samples=0), good(samples=17),
                 good(runner="riscv"), good(n_predict=10), good(sampler={"temperature": 0}),
                 good(sampler={"bogus": 1}), good(reasoning={"mode": "nope"}), dict(good(), extra=1),
                 good(n_predict=8192)]  # n_predict must leave room in the slot context
        for cfg in cases:
            with self.subTest(cfg=cfg):
                with self.assertRaises(C.ConfigError):
                    C.validate(cfg)

    def test_id_must_match_file_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "other.json").write_text(json.dumps(good()))
            with self.assertRaises(C.ConfigError):
                C.load("other", tmp)

    def test_gen_args_are_accepted_by_generate(self):
        cfg = C.validate(good(sampler={"temperature": 0.3}, reasoning={"mode": "server_flag", "value": None},
                              n_predict=512))
        args = C.gen_args(cfg)
        self.assertEqual(args[:4], ["--protocol", "v3-whole-fn-1", "--samples", "4"])
        self.assertIn("--sampler-json", args)
        self.assertIn("--reasoning-json", args)
        ns = type("A", (), {})()
        ns.sampler_json = args[args.index("--sampler-json") + 1]
        ns.reasoning_json = args[args.index("--reasoning-json") + 1]
        ns.protocol, ns.n_predict, ns.slots, ns.slot_ctx, ns.prompt_path, ns.n_cmpl, ns.threads = \
            "v3-whole-fn-1", 512, None, None, None, False, 4
        gc = G.make_config(ns, R.load(), "qwen35-4b")
        self.assertEqual(gc.sampler["temperature"], 0.3)
        self.assertEqual(gc.reasoning["mode"], "server_flag")

    def test_cli(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(C.main(["gen-args", "--config", "qwen35-9b-repair"]), 0)
        self.assertEqual(out.getvalue().split("\n")[:2], ["--protocol", "v3-repair-1"])
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(C.main(["show", "--config", "nope"]), 2)
            self.assertEqual(C.main(["check"]), 0)


if __name__ == "__main__":
    unittest.main()
