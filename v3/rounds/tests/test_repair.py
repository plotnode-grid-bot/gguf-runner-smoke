"""The repair prompt builder and its allow-list."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from v3.gen import generate as G
from v3.gen import prompts as P
from v3.rounds import repair as RP
from v3.rounds.tests.synth import SENTINEL, grade, make_round

ROOT = Path(__file__).resolve().parents[3]
TASKS = ROOT / "v3" / "tasks"


def all_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield str(k)
            yield from all_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from all_strings(v)


def poison(g):
    """Put SENTINEL into every field of a grade that the allow-list does not name."""
    for k in list(g):
        if k not in set(RP.ALLOWED_TOP) | {"sources", "stages", "candidate"}:
            g[k] = SENTINEL
    for k in list(g["candidate"]):
        if k not in RP.ALLOWED_IDENTITY:
            g["candidate"][k] = SENTINEL
    g["sources"]["hidden"] = SENTINEL
    for st in g["stages"]:
        keep = {"name", "ok"} | set(RP.ALLOWED_STAGES.get(st["name"], ()))
        for k in list(st):
            if k not in keep:
                st[k] = SENTINEL
        st["extra"] = SENTINEL
    g["stages"].append({"name": "run_hidden", "ok": False, "failures": [{"input": SENTINEL, "got": SENTINEL,
                                                                         "want": SENTINEL}]})
    return g


class AllowList(unittest.TestCase):
    def test_hidden_data_never_reaches_the_prompt(self):
        """Even a grade record that holds hidden data everywhere yields a clean prompt."""
        task = P.load_task(TASKS / "grid_walk")
        for status in ("compile_error", "signature_mismatch", "wrong_answer"):
            g = grade("m", "grid_walk", "s0", status, hidden=True, diagnostics="error[E0308]: mismatched types",
                      public_failures=[{"index": 0, "input": "(1, 2)", "got": "3", "want": "4"}])
            g = copy.deepcopy(g)
            g["seed"] = 987654321
            g["cases"] = 424242
            g["extra_future_field"] = {"inputs": [SENTINEL]}
            # Every stage gets hidden-looking extras, including allowed stages.
            for st in g["stages"]:
                st["hidden_note"] = SENTINEL
                st.setdefault("result", {})["hidden"] = SENTINEL
            self.assertIn(SENTINEL, json.dumps(g))
            view = RP.safe_view(g)
            text = json.dumps(view)
            self.assertNotIn(SENTINEL, text)
            self.assertNotIn("987654321", text)
            self.assertNotIn("424242", text)
            msgs = RP.build_messages(task, view)
            blob = json.dumps(msgs)
            self.assertNotIn(SENTINEL, blob, status)
            self.assertNotIn("987654321", blob)
            self.assertNotIn(g["behaviour_hash"], blob)

    def test_poison_every_non_allowed_field(self):
        g = grade("m", "grid_walk", "s0", "compile_error", diagnostics="error: x", errors=1)
        g = poison(copy.deepcopy(g))
        view = RP.safe_view(g)
        self.assertNotIn(SENTINEL, "".join(all_strings(view)))

    def test_view_keys_are_exactly_the_allow_list(self):
        view = RP.safe_view(grade("m", "t", "s0", "compile_error", diagnostics="d"))
        self.assertEqual(set(view), set(RP.ALLOWED_IDENTITY) | set(RP.ALLOWED_TOP)
                         | {"sources", "errors", "public_failures"})
        self.assertEqual(set(view["sources"]), set(RP.ALLOWED_SOURCES))

    def test_public_failures_only_from_run_public(self):
        g = grade("m", "t", "s0", "wrong_answer", hidden=True,
                  public_failures=[{"index": 0, "input": "in", "got": "a", "want": "b"}])
        view = RP.safe_view(g)
        self.assertEqual(view["public_failures"], [{"input": "in", "got": "a", "want": "b"}])
        g2 = grade("m", "t", "s0", "wrong_answer", hidden=True)
        self.assertEqual(RP.safe_view(g2)["public_failures"], [])


class Redact(unittest.TestCase):
    def test_redacted_view_is_the_same_view_and_clean(self):
        for status in ("compile_error", "signature_mismatch", "wrong_answer", "pass"):
            g = grade("m", "t", "s0", status, hidden=True, diagnostics="error: d", errors=3,
                      public_failures=[{"index": 0, "input": "i", "got": "g", "want": "w"}])
            red = RP.redact(g)
            self.assertEqual(RP.safe_view(red), RP.safe_view(g))
            self.assertNotIn(SENTINEL, json.dumps(red))
            self.assertNotIn("12345", json.dumps(red))  # the hidden seed
            poisoned = RP.redact(poison(copy.deepcopy(g)))
            self.assertNotIn(SENTINEL, json.dumps(poisoned))

    def test_export_then_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = make_round(Path(tmp) / "eval-side", 1, "qwen35-4b-fresh", ["grid_walk"],
                             {"grid_walk": ["compile_error"] * 4},
                             grade_kw={("grid_walk", "s1"): {"errors": 1, "diagnostics": "error: best",
                                                             "hidden": True}})
            views = Path(tmp) / "gen-side" / "r1-repair"
            self.assertEqual(RP.export(src, views), 4)
            for f in views.rglob("*.json"):
                self.assertNotIn(SENTINEL, f.read_text())
                self.assertNotIn("12345", f.read_text())
            chosen, skipped = RP.plan_repairs(Path(tmp) / "gen-side", 2, ["grid_walk"])
            self.assertEqual(chosen["grid_walk"]["diagnostics"], "error: best")


class Choose(unittest.TestCase):
    def v(self, status, errors=None, sid="s0", **kw):
        return RP.safe_view(grade("m", "t", sid, status, errors=errors, diagnostics=f"diag {sid}", **kw))

    def test_fewest_errors(self):
        view, why = RP.choose([(1, self.v("compile_error", 5, "s0")), (1, self.v("compile_error", 1, "s1")),
                               (2, self.v("wrong_answer", sid="s2"))])
        self.assertIsNone(why)
        self.assertEqual(view["sample_id"], "s1")

    def test_signature_mismatch_ranks_first(self):
        view, _ = RP.choose([(1, self.v("compile_error", 1, "s0")), (1, self.v("signature_mismatch", sid="s1"))])
        self.assertEqual(view["sample_id"], "s1")

    def test_not_eligible(self):
        self.assertEqual(RP.choose([])[1], "no earlier attempts")
        self.assertEqual(RP.choose([(1, self.v("wrong_answer"))])[1], "no attempt failed to compile")
        self.assertEqual(RP.choose([(1, self.v("compile_error", 1)), (1, self.v("pass"))])[1], "already solved")

    def test_public_feedback_is_opt_in(self):
        wa = self.v("wrong_answer", public_failures=[{"index": 0, "input": "x", "got": "1", "want": "2"}])
        self.assertIsNone(RP.choose([(1, wa)])[0])
        view, _ = RP.choose([(1, wa)], allow_public=True)
        text = RP.user_text({"prompt": "Task.", "signature": "pub fn t()"}, view)
        self.assertIn("it returned: 1", text)

    def test_fixed_source_is_shown_when_present(self):
        view = self.v("compile_error", 1, source="let x = 1;", fixed="let mut x = 1;")
        self.assertIn("let mut x = 1;", RP.user_text({"prompt": "T", "signature": "pub fn t()"}, view))

    def test_fences_survive_backticks_and_caps(self):
        src = "fn f() { let s = \"```\"; }\n" + "x" * (RP.MAX_SOURCE_CHARS + 50)
        view = self.v("compile_error", 1, source=src)
        text = RP.user_text({"prompt": "T", "signature": "pub fn t()"}, view)
        self.assertIn("````rust", text)
        self.assertIn("[... cut ...]", text)


class Build(unittest.TestCase):
    def test_cli_reads_only_earlier_rounds_and_feeds_generate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_round(root, 1, "qwen35-4b-fresh", ["grid_walk", "ring_ops", "sum_money"],
                       {"grid_walk": ["compile_error"] * 4, "ring_ops": ["wrong_answer"] * 4,
                        "sum_money": ["pass", "compile_error", "wrong_answer", "wrong_answer"]},
                       grade_kw={("grid_walk", "s2"): {"errors": 1, "source": "pub fn grid_walk() {}",
                                                       "diagnostics": "error: one"}})
            # A later round (3) must never be read for round 2.
            make_round(root, 3, "qwen35-9b-fresh", ["ring_ops"], {"ring_ops": ["compile_error"] * 4})
            out = root / "msgs.json"
            rc = RP.main(["build", "--prev", str(root), "--round", "2", "--tasks", "grid_walk,ring_ops,sum_money",
                          "--out", str(out)])
            self.assertEqual(rc, 0)
            msgs = G.load_messages(out, P.REPAIR)
            self.assertEqual(sorted(msgs), ["grid_walk"])
            user = msgs["grid_walk"][1]["content"]
            self.assertIn("error: one", user)
            self.assertIn("Signature:", user)
            self.assertIn(P.load_task(TASKS / "grid_walk")["signature"], user)
            self.assertEqual(msgs["grid_walk"][0]["content"], P.system_text(P.REPAIR))


if __name__ == "__main__":
    unittest.main()
