import json
import tempfile
import unittest
from pathlib import Path

from v3.gen import generate as G
from v3.realwork import prompts as PR
from v3.realwork import triage as T

DATA = Path(__file__).resolve().parents[1] / "data"


SAMPLE = DATA / "sample_tasks.jsonl"  # frozen records of the ten hand-proven mutants (target commit 26bd664)


def records(path=SAMPLE):
    return PR.load_records(path)


class PromptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recs = records()

    def test_sections_in_order(self):
        text = PR.build_messages(self.recs["sshsig-b01c66ecb9"])[1]["content"]
        heads = ["Write ONE new Rust `#[test]`", "## What `fingerprint` does", "## Function under test",
                 "## Where the test goes", "## Types and imports", "## Existing tests",
                 "## The bug (a mutant)", "## Rules", "## Output format"]
        at = [text.index(h) for h in heads]
        self.assertEqual(at, sorted(at))
        self.assertIn("the current tests still pass with this change", text.lower())
        self.assertNotIn("changed by cargo-mutants", text)

    def test_no_summary_without_doc(self):
        text = PR.build_messages(self.recs["privacy-gate-cd33e81644"])[1]["content"]
        self.assertNotIn("## What `", text)
        self.assertIn("is private", text)
        self.assertIn("format!", text)  # the privacy-gate rule

    def test_every_record_fits_the_budget(self):
        for rec in list(self.recs.values()) + list(records(DATA / "tasks.jsonl").values()):
            msgs = PR.build_messages(rec)
            size = sum(PR.est_tokens(m["content"]) for m in msgs)
            self.assertLessEqual(size, PR.BUDGET, rec["id"])

    def test_trimming_kicks_in_on_a_small_budget(self):
        rec = self.recs["sshsig-b01c66ecb9"]
        full, trims = PR.render(rec, 10 ** 6)
        small, trims2 = PR.render(rec, 300)
        self.assertEqual(trims, [])
        self.assertTrue(trims2)
        self.assertLess(len(small), len(full))

    def test_tests_file_scope_has_no_duplicate_import(self):
        lines = PR.scope_use_lines(self.recs["sshsig-b01c66ecb9"])
        self.assertNotIn("use sshsig::PublicKey;", lines)  # PublicKey is already imported
        lines = PR.scope_use_lines(self.recs["flynn-eddd2b8119"])
        self.assertIn("use flynn::util::clean;", lines)

    def test_task_source(self):
        src = G.load_task_source("mutants:" + str(SAMPLE), None)
        self.assertEqual(src.protocols, (PR.PROTOCOL,))
        ids = src.resolve("sshsig-426cc04c6c")
        task = src.load(ids[0])
        self.assertEqual(task["entry"], "pad32")
        self.assertTrue(task["signature"].startswith("fn pad32("))
        msgs = src.build_messages(task, PR.PROTOCOL, "Reasoning: low")
        self.assertTrue(msgs[0]["content"].endswith("Reasoning: low"))
        with self.assertRaises(SystemExit):
            src.resolve("nope")
        with self.assertRaises(ValueError):
            src.build_messages(task, "v3-whole-fn-1")

    def test_default_source_is_the_task_dir(self):
        src = G.load_task_source(None, Path(__file__).resolve().parents[2] / "tasks")
        self.assertEqual(src.kind, "dir")
        self.assertIn("v3-whole-fn-1", src.protocols)

    def test_dry_run_with_mutant_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc = G.main(["--model", "qwen35-4b", "--out", tmp, "--dry-run", "--samples", "2",
                         "--task-source", "mutants:" + str(SAMPLE), "--tasks", "flynn-eddd2b8119"])
            self.assertEqual(rc, 0)
            doc = json.loads((Path(tmp) / "dry-run" / "qwen35-4b" / "flynn-eddd2b8119.json").read_text())
            self.assertIn("clean", doc["messages"][1]["content"])
            self.assertEqual(doc["requests"][0]["temperature"], 0.0)


class TriageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recs = list(records().values())

    def _io(self):
        # Without the target checkout: mark the I/O helper names the README lists.
        return {r["file"]: {"blob", "ls_files", "load", "read_opt", "now_unix"} for r in self.recs}

    def test_drop_reasons(self):
        main_rs = dict(self.recs[0], id="flynn-main", file="crates/flynn/src/main.rs",
                       features=dict(self.recs[0]["features"], in_main_rs=True))
        recs = self.recs + [main_rs]
        missed = [r["mutant_name"] for r in recs] + ["crates/x/src/a.rs:1:1: replace * with + "]
        eq = {"privacy-gate-631aca56bf": "stand-in"}
        out = T.triage(recs, "/nonexistent", missed, eq, io_by_file=self._io())
        by = {d.get("id"): d["reason"] for d in out["dropped"]}
        self.assertEqual(by.get("privacy-gate-631aca56bf"), "equivalent")
        self.assertEqual(out["counts"]["const_initialiser"], 1)
        self.assertTrue(any(d["reason"] == "needs_io" and "main.rs" in d["detail"] for d in out["dropped"]))
        kept = {k["id"] for k in out["kept"]}
        self.assertEqual(len(kept) + len(out["dropped"]) - 1, len(recs))
        self.assertIn("privacy-gate-7ad283ce92", kept)
        self.assertEqual({k["id"]: k["proven_by"] for k in out["kept"]}["privacy-gate-7ad283ce92"], "luhn.rs")

    def test_comment_only_diff(self):
        rec = dict(self.recs[0], mutated_before=["    let a = 1; // one"],
                   mutated_after=["    let a = 1; /* ~ changed by cargo-mutants ~ */ // two"])
        self.assertTrue(T.comment_or_format_only(rec))
        rec = dict(rec, mutated_after=['    let a = 2;'])
        self.assertFalse(T.comment_or_format_only(rec))
        rec = dict(rec, mutated_before=['    f("a b")'], mutated_after=['    f("a  b")'])
        self.assertFalse(T.comment_or_format_only(rec))

    def test_proven_needs_the_test_to_call_the_function(self):
        """A manifest entry names a mutant by file:line:col text; on another commit that text can match
        another mutant. It only counts when the hand-written test calls the record's function."""
        rec = next(r for r in self.recs if r["id"] == "privacy-gate-7ad283ce92")
        self.assertEqual(T.proven_ids([rec]), {"privacy-gate-7ad283ce92": "luhn.rs"})
        other = dict(rec, id="x-1", function_short_name="phone_hit")
        self.assertEqual(T.proven_ids([other]), {})

    def test_committed_triage_matches_the_records(self):
        tri = json.loads((DATA / "triage.json").read_text())
        ids = set(records(DATA / "tasks.jsonl"))
        self.assertTrue({k["id"] for k in tri["kept"]} <= ids)
        self.assertEqual(tri["counts"]["kept"], len(tri["kept"]))
        target = json.loads((DATA / "target.json").read_text())
        self.assertEqual(tri["commit"], target["commit"])


if __name__ == "__main__":
    unittest.main()
