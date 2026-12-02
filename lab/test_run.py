import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab_run as R


class Run(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_model_still_writes_results_and_exits_zero(self):
        out = os.path.join(self.d, "out")
        rc = R.main(["run", "--experiments", "all-light", "--model-id", "m",
                     "--model-path", os.path.join(self.d, "nope.gguf"), "--out", out,
                     "--bin-dir", os.path.join(self.d, "nobin"), "--fetch-error", "download failed"])
        self.assertEqual(rc, 0)
        for name in ("probe", "threads", "determinism", "memory"):
            doc = json.load(open(os.path.join(out, name + ".json")))
            self.assertEqual(doc["experiment"], name)
            self.assertEqual(doc["meta"]["model_id"], "m")
            self.assertIn("machine", doc["meta"])
            if name != "probe":
                self.assertIn("download failed", doc["result"]["error"])
        self.assertTrue(os.path.exists(os.path.join(out, "SUMMARY.md")))

    def test_meta_has_required_fields(self):
        out = os.path.join(self.d, "out")
        model = os.path.join(self.d, "m.gguf")
        with open(model, "wb") as fh:
            fh.write(b"GGUFxxxx")
        R.main(["run", "--experiments", "probe", "--model-id", "m", "--model-path", model,
                "--out", out, "--bin-dir", os.path.join(self.d, "nobin")])
        meta = json.load(open(os.path.join(out, "probe.json")))["meta"]
        for k in ("run_id", "sha", "model_id", "gguf", "machine", "llama_build"):
            self.assertIn(k, meta)
        self.assertEqual(meta["gguf"]["size_bytes"], 8)
        self.assertEqual(len(meta["gguf"]["sha256"]), 64)
        for k in ("arch", "cpu_model", "nproc", "lscpu", "mem_total_kib"):
            self.assertIn(k, meta["machine"])

    def test_trim_raw(self):
        big = os.path.join(self.d, "raw.txt")
        help_ = os.path.join(self.d, "help-llama-cli.txt")
        with open(big, "w") as fh:
            fh.write("a" * 5000 + "MIDDLE" + "z" * 5000)
        with open(help_, "w") as fh:
            fh.write("h" * 5000)
        R.trim_raw(self.d, limit=1000)
        text = open(big).read()
        self.assertLess(len(text), 1200)
        self.assertIn("trimmed", text)
        self.assertTrue(text.startswith("a") and text.endswith("z"))
        self.assertEqual(len(open(help_).read()), 5000)

    def test_collect(self):
        src = os.path.join(self.d, "collected")
        for mid in ("m1", "m2"):
            p = os.path.join(src, "lab-" + mid)
            os.makedirs(p)
            json.dump({"x": 1}, open(os.path.join(p, "memory.json"), "w"))
            open(os.path.join(p, "SUMMARY.md"), "w").write("sum " + mid + "\n")
        os.makedirs(os.path.join(src, "other"))
        dest = os.path.join(self.d, "results", "lab", "123")
        rc = R.main(["collect", "--src", src, "--dest", dest, "--experiment", "memory",
                     "--runner", "x64"])
        self.assertEqual(rc, 0)
        idx = json.load(open(os.path.join(dest, "index.json")))
        self.assertEqual(idx["models"], ["m1", "m2"])
        self.assertIn("m1/memory.json", idx["json_files"])
        self.assertIn("sum m2", open(os.path.join(dest, "SUMMARY.md")).read())

    def test_collect_empty(self):
        dest = os.path.join(self.d, "dest")
        self.assertEqual(R.main(["collect", "--src", os.path.join(self.d, "none"),
                                 "--dest", dest]), 0)
        self.assertEqual(json.load(open(os.path.join(dest, "index.json")))["models"], [])

    def test_plan_writes_github_output(self):
        out = os.path.join(self.d, "gh_output")
        old_env = os.environ.get("GITHUB_OUTPUT")
        old_cwd = os.getcwd()
        os.environ["GITHUB_OUTPUT"] = out
        try:
            os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
            rc = R.main(["plan", "--experiment", "all-light", "--models", "qwen35-9b",
                         "--runner", "arm64"])
        finally:
            os.chdir(old_cwd)
            if old_env is None:
                del os.environ["GITHUB_OUTPUT"]
            else:
                os.environ["GITHUB_OUTPUT"] = old_env
        self.assertEqual(rc, 0)
        lines = dict(l.split("=", 1) for l in open(out).read().splitlines())
        self.assertEqual(lines["label"], "ubuntu-24.04-arm")
        self.assertEqual(json.loads(lines["matrix"])["include"][0]["id"], "qwen35-9b")
        self.assertEqual(lines["experiments"], "probe,threads,determinism,memory")

    def test_plan_error_exit_code(self):
        self.assertEqual(R.main(["plan", "--experiment", "probe", "--models", "nope-not-real"]), 1)


if __name__ == "__main__":
    unittest.main()
