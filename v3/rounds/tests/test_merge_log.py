"""Shard merging, round results, outcomes, the outcome log, backfill and publish."""
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from v3.rounds import log as L
from v3.rounds import merge as M
from v3.rounds import publish as PB
from v3.rounds import shards as S
from v3.rounds.tests.synth import EV_HASH, SENTINEL, candidate, grade, h, make_round, write


class Shards(unittest.TestCase):
    def test_merge(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "shards"
            for i, tasks in enumerate((["a", "c"], ["b", "c"])):
                sd = root / f"r1-cand-s{i}"
                for t in tasks:
                    write(sd / "candidates" / "m" / t / "s0.json", candidate("m", t, "s0"))
                write(sd / "gen" / "m" / "generation.json",
                      {"model": "m", "wall_s": 100.0 + i, "tasks": tasks, "arch": "aarch64",
                       "per_request": [{"task": t} for t in tasks], "server_error": None,
                       "totals": {"requests": 2, "generated_tokens": 50, "by_stop_reason": {"stop": 2}}})
                (sd / "gen" / "m" / "prompts").mkdir()
                (sd / "gen" / "m" / "prompts" / f"{tasks[0]}.txt").write_text("p")
            (root / "r1-cand-s0" / "candidates" / "m" / "a" / "bad name.json").write_text("{}")
            out = Path(tmp) / "incoming"
            res = S.merge(root, "m", out)
            self.assertEqual(res["copied"], 2)
            self.assertEqual(res["conflicts"], ["c/s0.json"])
            self.assertTrue((out / "candidates" / "m" / "a" / "s0.json").is_file())
            self.assertFalse((out / "candidates" / "m" / "c").exists())
            gen = json.loads((out / "gen" / "m" / "generation.json").read_text())
            self.assertEqual(gen["wall_s"], 201.0)
            self.assertEqual(gen["totals"], {"requests": 4, "generated_tokens": 100, "by_stop_reason": {"stop": 4}})
            self.assertEqual(len(gen["per_request"]), 4)
            self.assertEqual(len(gen["shards"]), 2)
            self.assertTrue((out / "gen" / "m" / "prompts" / "b.txt").is_file())

    def test_single_artifact_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "shards"
            write(root / "candidates" / "m" / "a" / "s0.json", candidate("m", "a", "s0"))
            self.assertEqual(S.merge(root, "m", Path(tmp) / "out")["copied"], 1)


class RoundsAndOutcomes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "rounds"
        tasks = ["grid_walk", "ring_ops", "sum_money", "parse_roman"]
        make_round(self.root, 1, "qwen35-4b-fresh", tasks, {
            "grid_walk": ["compile_error", "wrong_answer", "wrong_answer", "wrong_answer"],
            "ring_ops": ["wrong_answer", "pass", "wrong_answer", "pass"],
            "sum_money": ["wrong_answer"] * 4, "parse_roman": ["wrong_answer"] * 4}, wall_s=400.0)
        make_round(self.root, 2, "qwen35-9b-fresh", ["grid_walk", "sum_money", "parse_roman"], {
            "grid_walk": ["compile_error", "compile_error", "wrong_answer", "wrong_answer"],
            "sum_money": ["wrong_answer", "wrong_answer", "wrong_answer", "pass"],
            "parse_roman": ["wrong_answer"] * 4}, picked_by="explore", pick_probability=0.05,
            grade_kw={("sum_money", "s3"): {"behaviour_hash": h("b")}})
        make_round(self.root, 3, "qwen35-9b-repair", ["grid_walk", "parse_roman"],
                   {"grid_walk": ["pass", "wrong_answer"]}, skipped={"parse_roman": "no attempt failed to compile"})

    def tearDown(self):
        self.tmp.cleanup()

    def test_round_record(self):
        d = self.root / "r1-eval"
        plan = json.loads((d / "round.json").read_text())
        rec = M.round_record(plan, d / "eval" / "grades")
        self.assertEqual(rec["solved"], ["ring_ops"])
        self.assertEqual(rec["unsolved"], ["grid_walk", "sum_money", "parse_roman"])
        self.assertEqual(rec["status_counts"], {"compile_error": 1, "pass": 2, "wrong_answer": 13})

    def test_round_result_cli(self):
        d = self.root / "r2-eval"
        gh = Path(self.tmp.name) / "gh.txt"
        with contextlib.redirect_stdout(io.StringIO()):
            rc = M.main(["round-result", "--plan", str(d / "round.json"), "--grades", str(d / "eval" / "grades"),
                         "--out", str(Path(self.tmp.name) / "round.json"), "--github-output", str(gh)])
        self.assertEqual(rc, 0)
        kv = dict(line.split("=", 1) for line in gh.read_text().splitlines())
        self.assertEqual(json.loads(kv["unsolved"]), ["grid_walk", "parse_roman"])
        self.assertEqual(kv["unsolved_count"], "2")

    def test_outcomes(self):
        out = M.outcomes(self.root)
        by = {o["task"]: o for o in out["tasks"]}
        self.assertEqual(out["solved"], 3)
        self.assertEqual((by["ring_ops"]["round"], by["ring_ops"]["config"], by["ring_ops"]["sample_id"]),
                         (1, "qwen35-4b-fresh", "s1"))
        self.assertEqual(by["ring_ops"]["attempts_to_solve"], 4)
        self.assertEqual((by["sum_money"]["round"], by["sum_money"]["attempts_to_solve"]), (2, 8))
        self.assertEqual((by["grid_walk"]["round"], by["grid_walk"]["config"]), (3, "qwen35-9b-repair"))
        self.assertEqual(by["grid_walk"]["attempts"], 10)
        self.assertEqual(by["grid_walk"]["tokens_generated"], 1000)
        self.assertFalse(by["parse_roman"]["solved"])
        self.assertEqual(by["parse_roman"]["rounds"][-1]["skipped"], "no attempt failed to compile")

    def test_log_rows(self):
        rows = L.rows_for_rounds(self.root, "777")
        self.assertEqual(len(rows), 16 + 12 + 2)
        for r in rows:
            self.assertEqual(set(r), set(L.FIELDS))
        r2 = [r for r in rows if r["round"] == 2 and r["task_id"] == "sum_money" and r["sample_index"] == 3][0]
        self.assertEqual((r2["picked_by"], r2["pick_probability"]), ("explore", 0.05))
        self.assertTrue(r2["accepted"])
        self.assertIsNone(r2["reject_stage"])
        self.assertEqual(r2["behaviour_hash"], h("b"))
        self.assertEqual((r2["task_type"], r2["task_family"]), ("write-function", "numeric"))
        self.assertEqual((r2["config_id"], r2["model"], r2["kind"], r2["samples_k"]),
                         ("qwen35-9b-fresh", "qwen35-9b", "fresh", 4))
        self.assertEqual((r2["runner_arch"], r2["tokens_in"], r2["tokens_out"]), ("arm64", 300, 100))
        self.assertEqual(r2["runner_seconds_share"], round(600 / 12, 3))
        self.assertEqual((r2["eval_seconds"], r2["evaluator_hash"]), (1.5, EV_HASH))
        self.assertEqual(r2["attempt_id"], "777:r2:qwen35-9b-fresh:sum_money:s3")
        stages = {r["reject_stage"] for r in rows if not r["accepted"]}
        self.assertEqual(stages, {"compile", "run_hidden"})
        self.assertEqual(len({r["attempt_id"] for r in rows}), len(rows))

    def test_rows_hold_no_hidden_data_or_source(self):
        d = self.root / "r1-eval"
        write(d / "eval" / "grades" / "qwen35-4b" / "sum_money" / "s0.json",
              grade("qwen35-4b", "sum_money", "s0", "wrong_answer", hidden=True, source=SENTINEL + "src"))
        rows = L.rows_for_rounds(self.root, "1")
        blob = json.dumps(rows)
        self.assertNotIn(SENTINEL + "src", blob)
        self.assertNotIn(SENTINEL, blob)

    def test_reject_stage(self):
        self.assertEqual(L.reject_stage(None), "missing")
        self.assertEqual(L.reject_stage(grade("m", "t", "s0", "signature_mismatch")), "build_runner")
        pub = grade("m", "t", "s0", "wrong_answer", public_failures=[{"index": 0, "input": "i", "got": "g",
                                                                          "want": "w"}])
        self.assertEqual(L.reject_stage(pub), "run_public")

    def test_fail_shape(self):
        self.assertEqual(L.fail_shape(None), (None, None, None))
        # A compile_error carries its codes and has no case to point at.
        codes, index, cases = L.fail_shape(grade("m", "t", "s0", "compile_error"))
        self.assertEqual((codes, index, cases), (["E0308"], None, None))
        # An empty code list reads as None, not [].
        codes, index, cases = L.fail_shape(grade("m", "t", "s0", "pass"))
        self.assertIsNone(codes)
        self.assertIsNone(index)
        self.assertEqual(cases, 0)
        # A hidden-mode failure gives up its case number and nothing else.
        hid = grade("m", "t", "s0", "wrong_answer", hidden=True)
        codes, index, cases = L.fail_shape(hid)
        self.assertEqual((index, cases), (3, 4))
        # The public case is the first one found when both modes failed.
        both = grade("m", "t", "s0", "wrong_answer", hidden=True,
                     public_failures=[{"index": 1, "input": "i", "got": "g", "want": "w"}])
        self.assertEqual(L.fail_shape(both)[1], 1)

    def test_publish(self):
        dest = Path(self.tmp.name) / "results" / "v3" / "999"
        logf = Path(self.tmp.name) / "results" / "v3" / "log" / "attempts-999.jsonl"
        plan_only = self.root / "r4-plan"
        write(plan_only / "plan.json", {"round": 4, "config": {"id": "qwen3-8b-repair", "model": "qwen3-8b",
                                                                 "kind": "repair"},
                                        "tasks_in": ["parse_roman"], "attempted": [],
                                        "skipped": {"parse_roman": "no attempt failed to compile"},
                                        "picked_by": "set", "pick_probability": 1.0})
        run = {"mode": "configs", "picks": [], "tasks": ["grid_walk", "ring_ops", "sum_money", "parse_roman"],
               "unexpected": SENTINEL}
        res = PB.publish(self.root, dest, "999", logf, "abc", run)
        self.assertEqual(res, {"rounds": 4, "rows": 30, "solved": 3, "total": 4})
        for rel in ("round-1/round.json", "round-1/grades/qwen35-4b/ring_ops/s1.json",
                    "round-1/candidates/qwen35-4b/ring_ops/s1.json", "round-1/gen/qwen35-4b/generation.json",
                    "round-1/expected.json", "round-4/plan.json", "outcomes.json", "attempts.jsonl",
                    "board.md", "board.json", "run.json"):
            self.assertTrue((dest / rel).is_file(), rel)
        self.assertEqual(len(logf.read_text().splitlines()), 30)
        self.assertEqual(len(L.read_rows([logf.parent])), 30)
        self.assertNotIn(SENTINEL, (dest / "run.json").read_text())
        md = (dest / "board.md").read_text()
        self.assertIn("solved: 3 of 4 tasks", md)
        self.assertIn("nothing to attempt", md)
        board = json.loads((dest / "board.json").read_text())
        self.assertEqual(board["hidden_seeds"], [12345])
        self.assertAlmostEqual(board["accepted_tasks_per_runner_hour"], round(3 / ((400 + 600 + 600) / 3600), 3))


class Backfill(unittest.TestCase):
    def test_backfill_a_v3_run_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = make_round(tmp, 1, "qwen35-4b-fresh", ["grid_walk", "ring_ops"],
                             {"grid_walk": ["pass", "wrong_answer", "wrong_answer", "wrong_answer"],
                              "ring_ops": ["compile_error"] * 4})
            # Lay it out the way v3-run.yml publishes results/v3/<run>/.
            run = Path(tmp) / "results" / "v3" / "4242"
            shutil.copytree(src / "eval" / "grades", run / "grades")
            shutil.copytree(src / "incoming" / "candidates", run / "candidates")
            shutil.copytree(src / "incoming" / "gen", run / "gen")
            shutil.copyfile(src / "eval" / "expected.json", run / "expected.json")
            write(run / "manifest.json", {"header": {"run_id": "4242"}, "inputs": {"protocol": "v3-whole-fn-1"}})
            run_id, rows = L.backfill(run)
            self.assertEqual((run_id, len(rows)), ("4242", 8))
            self.assertTrue(all(r["picked_by"] == "benchmark" and r["pick_probability"] == 1.0 for r in rows))
            self.assertTrue(all(r["config_id"] == "qwen35-4b-fresh" for r in rows))
            self.assertEqual(sum(r["accepted"] for r in rows), 1)
            # A run that does not match a library configuration gets an ad hoc id.
            gen = json.loads((run / "gen" / "qwen35-4b" / "generation.json").read_text())
            gen["n_predict"] = 2048
            write(run / "gen" / "qwen35-4b" / "generation.json", gen)
            _, rows = L.backfill(run)
            self.assertEqual(rows[0]["config_id"], "adhoc.qwen35-4b.v3-whole-fn-1.k4")
            out = Path(tmp) / "log.jsonl"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(L.main(["backfill", "--run-dir", str(run), "--out", str(out)]), 0)
            self.assertEqual(len(out.read_text().splitlines()), 8)


if __name__ == "__main__":
    unittest.main()
