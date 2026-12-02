"""Prompt building, the stop rule against saved real replies, and composing."""
import json
import tempfile
import unittest
from pathlib import Path

from v3.eval.extract import extract
from v3.gen import prompts as P
from v3.gen.generate import compose, job_order, sample_plan, stop_reason_of

REPO = Path(__file__).resolve().parents[3]
REPLIES = Path(__file__).resolve().parent / "fixtures" / "replies"


def simulate_server(generated, stops, n_predict_chars=None):
    """What llama-server returns for a model that would write `generated`:
    content cut before the earliest stop string, plus stop_type and word."""
    cut, word = None, ""
    for s in stops:
        at = generated.find(s)
        if at >= 0 and (cut is None or at < cut):
            cut, word = at, s
    if cut is not None:
        return generated[:cut], "word", word
    if n_predict_chars is not None and len(generated) > n_predict_chars:
        return generated[:n_predict_chars], "limit", ""
    return generated, "eos", ""


def real_replies():
    """(name, reply starting with ```rust) from fixtures and, if present, results/."""
    seen = {}
    for path in sorted(REPLIES.glob("*.txt")):
        seen[path.name] = path.read_text(encoding="utf-8")
    import re
    for path in sorted(REPO.glob("results/**/*completion.txt")):
        text = path.read_text(encoding="utf-8", errors="replace")
        body = re.split(r"(?m)^\[ Prompt:", text)[0]
        body = re.split(r"(?m)^Exiting\.\.\.", body)[0]
        at = body.find("```rust\n")
        if at < 0:
            continue
        seen[path.relative_to(REPO).as_posix()] = body[at:]
    return sorted(seen.items())


def entry_of(reply):
    import re
    m = re.search(r"\bfn\s+([a-z_0-9]+)\s*[(<]", reply)
    return m.group(1) if m else None


class PromptTest(unittest.TestCase):
    def setUp(self):
        self.task = P.load_task(REPO / "v3" / "tasks" / "grid_walk")

    def test_whole_fn_messages(self):
        msgs = P.build_messages(self.task, P.WHOLE_FN)
        self.assertEqual([m["role"] for m in msgs], ["system", "user"])
        self.assertIn("one fenced rust code block", msgs[0]["content"])
        self.assertIn("no comments", msgs[0]["content"])
        user = msgs[1]["content"]
        self.assertTrue(user.startswith(self.task["prompt"].strip()))
        self.assertTrue(user.endswith("Signature:\n```rust\n" + self.task["signature"] + "\n```"))

    def test_body_only_messages(self):
        msgs = P.build_messages(self.task, P.BODY_ONLY)
        self.assertIn("Do not repeat the header", msgs[0]["content"])
        self.assertTrue(msgs[1]["content"].endswith("```rust\n" + self.task["signature"] + " {\n```"))

    def test_unknown_protocol(self):
        with self.assertRaises(ValueError):
            P.build_messages(self.task, "nope")

    def test_prompt_sha_covers_output_fields_only(self):
        body = {"prompt": [1, 2], "n_predict": 10, "temperature": 0.0, "seed": 1, "stop": ["\n```"],
                "cache_prompt": True, "stream": False}
        a = P.prompt_sha256(body)
        self.assertEqual(a, P.prompt_sha256(dict(body, cache_prompt=False)))
        for key, value in (("seed", 2), ("temperature", 0.7), ("prompt", [1, 3]), ("n_predict", 11),
                           ("stop", ["x"])):
            self.assertNotEqual(a, P.prompt_sha256(dict(body, **{key: value})), key)

    def test_every_real_task_builds(self):
        for task_json in sorted((REPO / "v3" / "tasks").glob("*/task.json")):
            task = P.load_task(task_json.parent)
            for proto in P.PROTOCOLS:
                if proto in P.EXTERNAL_MESSAGES:
                    with self.assertRaises(ValueError):
                        P.build_messages(task, proto)
                    continue
                self.assertIn(task["signature"], P.build_messages(task, proto)[1]["content"])

    def test_sample_plan(self):
        plan = sample_plan(4)
        self.assertEqual(plan[0], {"sample_id": "s0", "temperature": 0.0, "seed": 1})
        self.assertEqual([p["seed"] for p in plan[1:]], [1001, 1002, 1003])
        self.assertTrue(all(p["temperature"] == 0.7 for p in plan[1:]))
        with self.assertRaises(ValueError):
            sample_plan(0)

    def test_job_order_groups_and_deps(self):
        jobs, deps = job_order(["a", "b", "c"], sample_plan(2), 2)
        self.assertEqual(jobs, [("a", 0, 1), ("b", 0, 1), ("a", 1, 1), ("b", 1, 1), ("c", 0, 1), ("c", 1, 1)])
        self.assertEqual(deps[("a", 1, 1)], ("a", 0, 1))
        self.assertIsNone(deps[("c", 0, 1)])

    def test_job_order_n_cmpl_chunks(self):
        jobs, deps = job_order(["a", "b"], sample_plan(6), 4, group=4)
        self.assertEqual(jobs, [("a", 0, 1), ("b", 0, 1), ("a", 1, 4), ("b", 1, 4), ("a", 5, 1), ("b", 5, 1)])
        self.assertEqual(deps[("a", 5, 1)], ("a", 0, 1))
        jobs, _ = job_order(["a"], sample_plan(1), 4, group=4)
        self.assertEqual(jobs, [("a", 0, 1)])

    def test_stop_reason_mapping(self):
        self.assertEqual(stop_reason_of({"stop_type": "limit"}), "length")
        self.assertEqual(stop_reason_of({"stop_type": "word"}), "stop")
        self.assertEqual(stop_reason_of({"stop_type": "eos"}), "stop")
        self.assertEqual(stop_reason_of({"stop_type": "none"}), "unknown")
        self.assertEqual(stop_reason_of({}), "unknown")


class StopRuleTest(unittest.TestCase):
    """The prefill holds the opening fence, so "\\n```" fires on the closing one.

    For every saved real reply that starts with ```rust, we pretend the model
    wrote the same text after the prefill and check that the stored reply
    extracts to exactly the same source as the full original reply.
    """

    def test_real_replies(self):
        cases = real_replies()
        self.assertGreaterEqual(len(cases), 20)
        checked = 0
        for name, reply in cases:
            entry = entry_of(reply)
            if not entry:
                continue
            want = extract(reply, entry, "stop")
            if want.status != "ok":
                continue
            generated = reply[len(P.PREFILL):]
            content, stop_type, word = simulate_server(generated, P.STOP_STRINGS)
            raw, _, echo = compose(P.WHOLE_FN, {"entry": entry, "signature": ""}, content, stop_type, word)
            self.assertFalse(echo, name)
            got = extract(raw, entry, "stop")
            self.assertEqual(got.status, "ok", name)
            self.assertEqual(got.source, want.source, name)
            if stop_type == "word" and word == P.FENCE_STOP:
                self.assertTrue(raw.endswith("\n```"), name)
            checked += 1
        self.assertGreaterEqual(checked, 20)

    def test_without_prefill_the_stop_would_hit_the_opening_fence(self):
        reply = "Here is the code:\n```rust\npub fn f() {}\n```\n"
        content, _, _ = simulate_server(reply, P.STOP_STRINGS)
        self.assertEqual(content, "Here is the code:")

    def test_doc_comment_fence_does_not_stop(self):
        gen = "/// Example:\n/// ```\n/// f();\n/// ```\npub fn f() {}\n```\nDone"
        content, stop_type, word = simulate_server(gen, P.STOP_STRINGS)
        self.assertEqual((stop_type, word), ("word", P.FENCE_STOP))
        self.assertTrue(content.endswith("pub fn f() {}"))

    def test_truncated_reply_grades_truncated(self):
        raw, _, _ = compose(P.WHOLE_FN, {"entry": "f", "signature": ""}, "pub fn f() {\n    loop {", "limit", "")
        self.assertEqual(raw, "```rust\npub fn f() {\n    loop {")
        self.assertEqual(extract(raw, "f", "length").status, "truncated")

    def test_end_marker_stop(self):
        raw, _, _ = compose(P.WHOLE_FN, {"entry": "f", "signature": ""}, "pub fn f() {}\n", "word", "<|im_end|>")
        self.assertEqual(raw, "```rust\npub fn f() {}\n")
        self.assertEqual(extract(raw, "f", "stop").source.strip(), "pub fn f() {}")

    def test_prefill_echo(self):
        raw, _, echo = compose(P.WHOLE_FN, {"entry": "f", "signature": ""}, "```rust\npub fn f() {}", "word", P.FENCE_STOP)
        self.assertTrue(echo)
        self.assertEqual(raw, "```rust\npub fn f() {}\n```")


class BodyOnlyTest(unittest.TestCase):
    task = {"entry": "add", "signature": "pub fn add(a: u32, b: u32) -> u32"}

    def test_wrap(self):
        raw, wrapped, _ = compose(P.BODY_ONLY, self.task, "a + b", "word", P.FENCE_STOP)
        self.assertEqual(raw, "```rust\na + b\n```")
        self.assertEqual(wrapped, "```rust\npub fn add(a: u32, b: u32) -> u32 {\n    a + b\n}\n```\n")
        self.assertEqual(extract(wrapped, "add", "stop").source.strip(),
                         "pub fn add(a: u32, b: u32) -> u32 {\n    a + b\n}")

    def test_whole_function_is_not_wrapped_again(self):
        content = "pub fn add(a: u32, b: u32) -> u32 {\n    a + b\n}"
        raw, wrapped, _ = compose(P.BODY_ONLY, self.task, content, "word", P.FENCE_STOP)
        self.assertEqual(wrapped, raw)

    def test_truncated_body_is_left_alone(self):
        raw, wrapped, _ = compose(P.BODY_ONLY, self.task, "let x = {", "limit", "")
        self.assertEqual(wrapped, raw)
        self.assertEqual(extract(wrapped, "add", "length").status, "truncated")

    def test_whole_fn_has_no_wrapped(self):
        _, wrapped, _ = compose(P.WHOLE_FN, self.task, "x", "word", P.FENCE_STOP)
        self.assertIsNone(wrapped)


if __name__ == "__main__":
    unittest.main()
