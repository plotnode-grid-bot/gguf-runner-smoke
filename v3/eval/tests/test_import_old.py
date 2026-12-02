import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from v3.eval.tools import import_old_results as imp
from v3.schema.candidate import validate_candidate

BANNER = "Loading model...\n\nbuild      : b1\n\navailable commands:\n  /exit\n\n\n"
REPLY = "```rust\npub fn f() -> u8 { 1 }\n```"


def transcript(prompt):
    return BANNER + "> " + prompt + "\n" + REPLY + "\n\n[ Prompt: 20.0 t/s | Generation: 5.5 t/s ]\n\n\nExiting...\n"


class Isolate(unittest.TestCase):
    def test_truncated_echo(self):
        reply, note = imp.isolate_reply(transcript("Write f.\n\nIt does ... (truncated)"))
        self.assertEqual(reply, REPLY)
        self.assertEqual(note, "after truncated echo")

    def test_known_prompt(self):
        reply, note = imp.isolate_reply(transcript("Write f.\nReturn 1."), ["Write f.\nReturn 1."])
        self.assertEqual(reply, REPLY)

    def test_unknown_prompt_keeps_text(self):
        reply, note = imp.isolate_reply(transcript("Write f."))
        self.assertTrue(reply.startswith("Write f."))
        self.assertEqual(note, "prompt echo not removed")


class Wrap(unittest.TestCase):
    SIG = "pub fn f(x: u8) -> u8"

    def test_body_only_is_wrapped(self):
        out = imp.wrap_body("```rust\nfn helper() -> u8 { 1 }\nx + helper()\n```", "f", self.SIG, "stop")
        self.assertTrue(out.startswith("```rust\npub fn f(x: u8) -> u8 {\n    fn helper"))
        from v3.eval.extract import extract
        self.assertEqual(extract(out, "f").status, "ok")

    def test_full_function_left_alone(self):
        self.assertIsNone(imp.wrap_body("```rust\npub fn f(x: u8) -> u8 { x }\n```", "f", self.SIG, "stop"))

    def test_truncated_left_alone(self):
        self.assertIsNone(imp.wrap_body("```rust\nlet y = x +", "f", self.SIG, "length"))

    def test_no_block_left_alone(self):
        self.assertIsNone(imp.wrap_body("just words", "f", self.SIG, "stop"))


class Import(unittest.TestCase):
    def test_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            run = repo / "results" / "harness" / "runs" / "12345678" / "m1"
            latest = repo / "results" / "harness" / "v1" / "latest" / "m1"
            for base in (run, latest):
                base.mkdir(parents=True)
                (base / "f.completion.txt").write_text(transcript("Write f. ... (truncated)"))
                (base / "f.attempt0.completion.txt").write_text(transcript("Write f. ... (truncated)").replace("1 }", "2 }"))
                (base / "f.grade.json").write_text(json.dumps({"language": "rust", "protocol": "harness-v1",
                                                               "hit_cap": True, "passed": True}))
                (base / "g.completion.txt").write_text(transcript("x ... (truncated)"))
                (base / "g.grade.json").write_text(json.dumps({"protocol": "arena-v1"}))
            out = repo / "out"
            with redirect_stdout(io.StringIO()) as buf:
                imp.main(["--results", str(repo / "results"), "--repo", str(repo), "--out", str(out)])
            summary = json.loads(buf.getvalue())
            self.assertEqual(summary["written"], 2)
            self.assertEqual(summary["skipped"], {"duplicate copy": 2, "not rust": 2})
            a1 = json.loads((out / "m1" / "f" / "r12345678-a1.json").read_text())
            a0 = json.loads((out / "m1" / "f" / "r12345678-a0.json").read_text())
            self.assertEqual(a1["raw_completion"], REPLY)
            self.assertEqual(a1["stop_reason"], "length")
            self.assertIn("2 }", a0["raw_completion"])
            self.assertNotIn("passed", a1)
            validate_candidate(a1)


if __name__ == "__main__":
    unittest.main()
