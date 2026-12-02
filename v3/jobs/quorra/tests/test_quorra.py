"""QUORRA formaliser job: corpus loader, prompt, strict parser, scorer, collector, task source."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from v3.gen import generate as G
from v3.jobs.quorra import collect as C
from v3.jobs.quorra import plan as PL
from v3.jobs.quorra import prompt as QP
from v3.jobs.quorra import score as S
from v3.jobs.quorra.corpus import Corpus
from v3.jobs.quorra.source import QuorraTaskSource

HERE = Path(__file__).resolve().parent
E6 = HERE.parent / "corpora" / "E6"
ROOT = HERE.parents[3]


def tiny_corpus(root):
    """A two-requirement corpus in the delivered schema, written from scratch."""
    d = Path(root) / "T1"
    d.mkdir()
    (d / "reqs.md").write_text("# reqs\n\nREQ-1 (x): Doors open on green.\n\nREQ-2 (y): Lights are off at night.\n")
    (d / "scenarios.json").write_text(json.dumps({
        "REQ-1": {"labels": ["open", "shut"], "scenarios": [{"id": "1.01", "text": "Green."},
                                                            {"id": "1.02", "text": "Amber."}]},
        "REQ-2": {"labels": ["on", "off", "either"], "scenarios": [{"id": "2.01", "text": "Midnight."}]}}))
    a = {"1.01": {"label": "open", "unsure": False, "assumption": ""},
         "1.02": {"label": "shut", "unsure": False, "assumption": ""},
         "2.01": {"label": "off", "unsure": False, "assumption": ""}}
    b = json.loads(json.dumps(a)); b["1.02"]["label"] = "open"
    for tag, ans in (("A", a), ("B", b), ("C", a)):
        (d / f"answers-{tag}.json").write_text(json.dumps(ans))
    (d / "disputed.json").write_text(json.dumps({"ids": ["1.02"]}))
    return d


class CorpusTests(unittest.TestCase):
    def test_e6_loads_and_matches_the_delivered_result(self):
        c = Corpus(E6)
        self.assertEqual((len(c.ids), len(c.scenarios)), (60, 5))
        self.assertEqual(c.disputed, ["1.09", "2.05", "2.06", "3.07", "5.10"])
        self.assertEqual(sorted(c.human_tags()), ["A", "B", "C"])
        # The disputed ids are exactly where the three human sets do not all agree.
        split = [i for i in c.ids if len({c.answers[t][i]["label"] for t in c.human_tags()}) > 1]
        self.assertEqual(split, c.disputed)

    def test_a_new_corpus_drops_in_without_code_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            c = Corpus(tiny_corpus(tmp))
            self.assertEqual(c.ids, ["1.01", "1.02", "2.01"])
            self.assertEqual(c.allowed("2.01"), ["on", "off", "either"])
            src = QuorraTaskSource(Path(tmp) / "T1")
            self.assertEqual(src.resolve("REQ-1"), ["1.01", "1.02"])
            self.assertEqual(src.resolve("2.01, 1.01"), ["2.01", "1.01"])


class PromptTests(unittest.TestCase):
    def test_model_sees_one_requirement_one_scenario_and_no_answers(self):
        src = QuorraTaskSource(E6)
        task = src.load("2.05")
        text = "\n".join(m["content"] for m in src.build_messages(task, QP.PROTOCOL))
        self.assertIn("REQ-2", text)
        for other in ("REQ-1 ", "REQ-3", "REQ-4", "REQ-5"):
            self.assertNotIn(other, text)
        for label in task["labels"]:
            self.assertIn(label, text)
        self.assertNotIn("disputed", text.lower())
        self.assertEqual(text.count("Situation:"), 1)

    def test_strict_parse(self):
        ok = ["a", "b"]
        good = '{"label": "a", "unsure": true, "assumption": "x"}'
        self.assertEqual(QP.parse_reply(good, ok)[0], {"label": "a", "unsure": True, "assumption": "x"})
        self.assertEqual(QP.parse_reply("```json\n" + good + "\n```", ok)[0]["label"], "a")
        for bad in ("", "I think a.", '{"label": "c", "unsure": false, "assumption": ""}', '{"label": "a"',
                    '{"unsure": false}', '["a"]', '{"label": "A", "unsure": false, "assumption": ""}'):
            parsed, err = QP.parse_reply(bad, ok)
            self.assertIsNone(parsed, bad)
            self.assertTrue(err)


class ScoreTests(unittest.TestCase):
    def setUp(self):
        self.c = Corpus(E6)

    def test_each_human_set_recalls_all_disputed_and_adds_nothing_new(self):
        for tag in self.c.human_tags():
            r = S.score_sample(self.c, self.c.answers[tag])
            self.assertEqual((r["recall"], r["recall_of"], r["new_disagreements"], r["failures"]), (5, 5, 0, 0))

    def test_a_model_that_copies_the_majority_recalls_nothing(self):
        ans = {i: {"label": S.majority_label(self.c, i), "unsure": False, "assumption": ""} for i in self.c.ids}
        r = S.score_sample(self.c, ans)
        self.assertEqual((r["recall"], r["new_disagreements"], r["label_extra_total"], r["extra_total"]), (0, 0, 0, 0))

    def test_new_disagreement_noise_and_failure_are_counted(self):
        ans = {i: {"label": S.majority_label(self.c, i), "unsure": False, "assumption": ""} for i in self.c.ids}
        human = {self.c.answers[t]["4.03"]["label"] for t in self.c.human_tags()}
        ans["4.03"]["label"] = next(l for l in self.c.allowed("4.03") if l not in human)
        ans["4.04"]["unsure"] = True                 # an unsure flag only: noise "with unsure", not "labels only"
        ans["5.01"] = {"failed": "bad json"}
        ans["1.09"]["unsure"] = True                 # a disputed id flagged unsure counts as recalled
        r = S.score_sample(self.c, ans)
        self.assertEqual([n["id"] for n in r["new"]], ["4.03"])
        self.assertEqual((r["failures"], r["recall"], r["label_extra_total"], r["extra_total"]), (1, 1, 1, 2))

    def test_stability(self):
        a = self.c.answers["A"]
        self.assertEqual(S.stability(self.c, [a, a, a])["all_samples_agree_share"], 1.0)
        trio = S.stability(self.c, [self.c.answers[t] for t in self.c.human_tags()])
        self.assertEqual(round(trio["all_samples_agree_share"] * 60), 55)


class CollectTests(unittest.TestCase):
    def test_raw_replies_become_answer_files_and_a_table(self):
        c = Corpus(E6)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for sample in ("s0", "s1"):
                for sid in c.ids:
                    d = root / "candidates" / "m1" / sid
                    d.mkdir(parents=True, exist_ok=True)
                    raw = json.dumps(c.answers["B"][sid])
                    if (sid, sample) == ("5.01", "s0"):
                        raw = "The answer is built."
                    if (sid, sample) == ("5.02", "s0"):
                        continue                              # a missing reply is a failure too
                    (d / f"{sample}.json").write_text(json.dumps({"raw_completion": raw, "stop_reason": "stop"}))
            (root / "gen" / "m1").mkdir(parents=True)
            (root / "gen" / "m1" / "generation.json").write_text(json.dumps({"wall_s": 600}))
            with contextlib.redirect_stdout(io.StringIO()):
                rc = C.main(["--corpus", str(E6), "--candidates", str(root / "candidates"), "--gen", str(root / "gen"),
                             "--out", str(root / "out")])
            self.assertEqual(rc, 0)
            row = json.loads((root / "out" / "table.json").read_text())["rows"][0]
            self.assertEqual((row["model"], row["failures"], row["recall"], row["minutes_per_60"]), ("m1", 2, "5/5", 5.0))
            s0 = json.loads((root / "out" / "m1" / "answers-s0.json").read_text())
            self.assertEqual(sorted(s0), sorted(c.ids))
            self.assertIn("failed", s0["5.01"])
            self.assertIn("failed", s0["5.02"])
            self.assertEqual(s0["1.01"], c.answers["B"]["1.01"])


class ImportTests(unittest.TestCase):
    def test_rename_and_refusal(self):
        from v3.jobs.quorra import import_corpus as IC
        with tempfile.TemporaryDirectory() as tmp:
            src = tiny_corpus(tmp)
            (src / "scenarios.json").write_text((src / "scenarios.json").read_text().replace(
                "Green.", "Green. Zed pressed it."))
            with contextlib.redirect_stdout(io.StringIO()):
                IC.main(["--src", str(src), "--name", "T2", "--replace", "Zed=the Owner", "--dest-root", tmp])
            dest = Path(tmp) / "T2"
            c = Corpus(dest)
            self.assertEqual(c.id_text["1.01"], "Green. The Owner pressed it.")
            self.assertNotIn("Zed", "".join(p.read_text() for p in dest.iterdir()))
            (src / "reqs.md").write_text((src / "reqs.md").read_text() + "\nMail someone@example.org\n")
            with self.assertRaises(SystemExit):
                IC.main(["--src", str(src), "--name", "T3", "--dest-root", tmp])
            self.assertFalse((Path(tmp) / "T3").exists())

    def test_committed_corpora_hold_no_contact_details(self):
        from v3.jobs.quorra import import_corpus as IC
        for f in (HERE.parent / "corpora").rglob("*"):
            if f.is_file() and f.name != "provenance.json":
                for what, rx in IC.LEFTOVER:
                    self.assertIsNone(rx.search(f.read_text()), f"{f.name}: {what}")


class GeneratorHookTests(unittest.TestCase):
    def test_source_spec_and_no_code_fence_prefill(self):
        src = G.load_task_source(f"quorra:{E6}", "unused")
        self.assertEqual((src.kind, src.default_protocol, len(src.resolve("all"))), ("quorra", QP.PROTOCOL, 60))
        self.assertTrue(src.no_prefill)

    def test_plan_checks_inputs(self):
        p = PL.check("gpt-oss-20b, qwen35-9b", "E6", "3", "arm64")
        self.assertEqual((p["models"], p["samples"], p["scenarios"]), (["gpt-oss-20b", "qwen35-9b"], 3, 60))
        for bad in (("nope", "E6", "3", "arm64"), ("qwen35-9b", "../E6", "3", "arm64"),
                    ("qwen35-9b", "E6", "9", "arm64"), ("qwen35-9b", "E6", "3", "mac")):
            with self.assertRaises(SystemExit):
                PL.check(*bad)

    def test_workflow_is_hand_started_and_least_privilege(self):
        import yaml
        wf = yaml.safe_load((ROOT / ".github" / "workflows" / "v3-quorra.yml").read_text())
        self.assertEqual(list(wf[True]), ["workflow_dispatch"])          # yaml reads the key "on" as True
        self.assertEqual(wf["permissions"], {})
        self.assertEqual(wf["jobs"]["score"]["permissions"], {})
        writers = [n for n, j in wf["jobs"].items() if (j.get("permissions") or {}).get("contents") == "write"]
        self.assertEqual(writers, ["publish"])


if __name__ == "__main__":
    unittest.main()
