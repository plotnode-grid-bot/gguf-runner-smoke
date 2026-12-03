"""Generation shards: the plan matrix, the split, the generator, fold, completeness, board and backfill."""
import contextlib
import io
import json
import random
import shutil
import tempfile
import unittest
from pathlib import Path

from v3.board import assemble as A
from v3.board import build_board as B
from v3.eval import complete as CP
from v3.eval.evaluate import load_tasks
from v3.gen import plan
from v3.gen import shards as SH
from v3.gen.tests.fake import RunningFake, make_tasks
from v3.gen.tests.test_generate import run_main
from v3.rounds import log as L
from v3.rounds.tests.synth import EV_HASH, candidate, config, grade, write

ROOT = Path(__file__).resolve().parents[3]
HINTED = {"gemma4-12b": 5, "granite-4-2-8b": 5, "lfm25-24b-a2b": 5, "gemma4-26b-a4b-iq3": 3,
          "ornith-1-5-9b": 3, "qwen3-coder-30b-a3b": 3, "qwen3-coder-reap-25b-a3b": 3, "deepseek-coder-6.7b": 2,
          "gemma4-e4b": 2, "gpt-oss-20b": 2, "qwen3-8b": 2, "qwen35-4b": 2, "qwen35-9b": 2, "qwen36-35b-a3b": 2,
          "gemma4-e2b": 1}


def load(path):
    return json.loads(Path(path).read_text())


class PlanMatrix(unittest.TestCase):
    def test_auto_at_83_tasks_by_4_samples(self):
        models = list(HINTED) + ["gemma4-26b-a4b", "qwen25-coder-3b"]  # no hint: one shard
        p = plan.check(",".join(models), "all", "4", "v3-whole-fn-1", "model", shards="auto")
        self.assertEqual(len(p["tasks"]), 83)
        got = {}
        for row in p["matrix"]:
            got.setdefault(row["model"], []).append(row)
        want = dict(HINTED, **{"gemma4-26b-a4b": 1, "qwen25-coder-3b": 1})
        self.assertEqual({m: len(r) for m, r in got.items()}, want)
        for m, rows in got.items():
            self.assertEqual([r["shard"] for r in rows], list(range(want[m])))
            self.assertTrue(all(r["shards"] == want[m] for r in rows))
        self.assertEqual(got["gemma4-e2b"][0]["artifact"], "cand-gemma4-e2b")
        self.assertEqual(got["gemma4-12b"][3]["artifact"], "cand-gemma4-12b-s3of5")
        # Every shard's expected time stays within half the deadline.
        hints = plan.shard_hints()
        for m, n in HINTED.items():
            self.assertLessEqual(hints[m] * 83 * 4 / n, SH.DEADLINE_MINUTES * 60 * SH.TARGET_FRACTION)

    def test_auto_is_one_shard_for_a_small_run(self):
        p = plan.check("gemma4-12b", "grid_walk,ring_ops", "4", "v3-whole-fn-1", "model", shards="auto")
        self.assertEqual(p["matrix"], [{"model": "gemma4-12b", "shard": 0, "shards": 1,
                                        "artifact": "cand-gemma4-12b"}])

    def test_fixed_count(self):
        p = plan.check("qwen35-4b,gemma4-e2b", "all", "4", "v3-whole-fn-1", "model", shards="3")
        self.assertEqual([(r["model"], r["shard"], r["shards"]) for r in p["matrix"]],
                         [("qwen35-4b", i, 3) for i in range(3)] + [("gemma4-e2b", i, 3) for i in range(3)])
        one = plan.check("qwen35-4b", "all", "4", "v3-whole-fn-1", "model", shards="1")
        self.assertEqual(one["matrix"], [{"model": "qwen35-4b", "shard": 0, "shards": 1,
                                          "artifact": "cand-qwen35-4b"}])
        # Never more shards than tasks.
        two = plan.check("qwen35-4b", "grid_walk,ring_ops", "4", "v3-whole-fn-1", "model", shards="8")
        self.assertEqual(len(two["matrix"]), 2)

    def test_bad_shards(self):
        for bad in ("0", "9", "x", "", "2.5"):
            with self.assertRaises(ValueError):
                plan.check("qwen35-4b", "all", "1", "v3-whole-fn-1", "512", shards=bad)

    def test_too_many_jobs(self):
        ids = [r["id"] for r in load(ROOT / "pool.json")][:33] + list(HINTED)
        ids = list(dict.fromkeys(ids))[:40]
        if len(ids) * 8 <= plan.MAX_JOBS:
            self.skipTest("not enough known models")
        with self.assertRaises(ValueError) as ctx:
            plan.check(",".join(ids), "all", "1", "v3-whole-fn-1", "512", shards="8")
        self.assertIn("generate jobs", str(ctx.exception))

    def test_cli_writes_the_matrix(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.txt"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = plan.main(["check", "--models", "gemma4-12b", "--tasks", "all", "--samples", "4",
                                "--protocol", "v3-whole-fn-1", "--n-predict", "model", "--shards", "auto",
                                "--github-output", str(out)])
            self.assertEqual(rc, 0)
            lines = dict(line.split("=", 1) for line in out.read_text().splitlines())
            m = json.loads(lines["matrix"])
            self.assertEqual([r["shard"] for r in m["include"]], [0, 1, 2, 3, 4])
            self.assertEqual(json.loads(lines["models"]), ["gemma4-12b"])


class Split(unittest.TestCase):
    def test_deterministic_round_robin(self):
        ids = plan.catalog_tasks()
        for n in range(1, SH.MAX_SHARDS + 1):
            parts = [SH.split(ids, n, i) for i in range(n)]
            self.assertEqual(sorted(t for p in parts for t in p), sorted(ids))
            self.assertEqual(sum(len(p) for p in parts), len(ids))
            self.assertLessEqual(max(map(len, parts)) - min(map(len, parts)), 1)
            shuffled = list(ids)
            random.Random(n).shuffle(shuffled)
            self.assertEqual([SH.split(shuffled, n, i) for i in range(n)], parts)
        self.assertEqual(SH.split(["d", "a", "c", "b", "e"], 2, 0), ["a", "c", "e"])
        self.assertEqual(SH.split(["d", "a", "c", "b", "e"], 2, 1), ["b", "d"])

    def test_families_mix(self):
        cat = {t["id"]: t.get("family") for t in load(ROOT / "v3" / "tasks" / "catalog.json")["tasks"]}
        families = set(cat.values())
        for n in (2, 5, 8):
            for i in range(n):
                self.assertEqual({cat[t] for t in SH.split(list(cat), n, i)}, families)

    def test_bad_shard(self):
        for n, i in ((0, 0), (9, 0), (2, 2), (2, -1)):
            with self.assertRaises(ValueError):
                SH.split(["a"], n, i)


TASKS = ["t_ok", "t_echo", "t_marker", "t_long", "t_slow"]


class Generator(unittest.TestCase):
    """generate.py with --shard-index/--shard-count against the fake server."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.out = self.root / "out"
        self.tdir = make_tasks(self.root, TASKS)
        self.fake = RunningFake(self.root)

    def tearDown(self):
        self.fake.stop()
        self.tmp.cleanup()

    def gen(self, out, extra):
        return run_main(["--model", "m1", "--out", str(out), "--tasks", ",".join(TASKS), "--tasks-dir",
                         str(self.tdir), "--meta", str(self.root / "no-meta.json"), "--run-id", "123",
                         "--samples", "2", "--n-predict", "300", "--server-url", self.fake.url] + extra)

    def test_shards_then_fold(self):
        for i in range(3):
            self.assertEqual(self.gen(self.out, ["--shard-index", str(i), "--shard-count", "3"]), 0)
        self.assertFalse((self.out / "gen" / "m1" / "generation.json").exists())
        for i in range(3):
            g = load(self.out / "gen" / "m1" / "shards" / f"s{i}" / "generation.json")
            self.assertEqual(g["shard"], {"index": i, "count": 3, "tasks": SH.split(TASKS, 3, i)})
            self.assertEqual(g["tasks"], SH.split(TASKS, 3, i))
            self.assertEqual({r["task"] for r in g["per_request"]}, set(SH.split(TASKS, 3, i)))
            self.assertEqual(g["totals"]["requests"], 2 * len(SH.split(TASKS, 3, i)))
        files = sorted(p.relative_to(self.out / "candidates" / "m1").as_posix()
                       for p in (self.out / "candidates" / "m1").rglob("*.json"))
        self.assertEqual(files, sorted(f"{t}/s{k}.json" for t in TASKS for k in range(2)))

        report = SH.fold(self.out)
        self.assertEqual(report["m1"], {"problems": [], "shard_count": 3, "shards_missing": []})
        g = load(self.out / "gen" / "m1" / "generation.json")
        self.assertNotIn("shard", g)
        self.assertEqual(g["tasks"], sorted(TASKS))
        self.assertEqual(g["totals"]["requests"], 2 * len(TASKS))
        self.assertEqual(len(g["per_request"]), 2 * len(TASKS))
        self.assertEqual([s["index"] for s in g["shards"]], [0, 1, 2])
        self.assertAlmostEqual(g["wall_s"], sum(s["wall_s"] for s in g["shards"]), places=2)
        self.assertEqual(sorted(p.name for p in (self.out / "gen" / "m1" / "prompts").iterdir()),
                         sorted(f"{t}.txt" for t in TASKS))

        # Same records as an unsharded run, apart from timings.
        whole = self.root / "whole"
        self.assertEqual(self.gen(whole, []), 0)
        g1 = load(whole / "gen" / "m1" / "generation.json")
        self.assertNotIn("shard", g1)
        self.assertFalse((whole / "gen" / "m1" / "shards").exists())
        for t in TASKS:
            for k in range(2):
                a = load(self.out / "candidates" / "m1" / t / f"s{k}.json")
                b = load(whole / "candidates" / "m1" / t / f"s{k}.json")
                self.assertEqual(a["raw_completion"], b["raw_completion"])
                self.assertEqual(a["prompt_sha256"], b["prompt_sha256"])

    def test_one_shard_is_the_old_layout(self):
        self.assertEqual(self.gen(self.out, ["--shard-index", "0", "--shard-count", "1"]), 0)
        self.assertNotIn("shard", load(self.out / "gen" / "m1" / "generation.json"))
        self.assertFalse((self.out / "gen" / "m1" / "shards").exists())
        self.assertEqual(SH.fold(self.out), {})

    def test_bad_shard_args(self):
        for extra in (["--shard-index", "3", "--shard-count", "3"], ["--shard-count", "9"]):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                self.gen(self.out, extra)


def shard_doc(model, i, n, tasks, samples, wall_s, base=None):
    doc = dict(base or {}, model=model, wall_s=wall_s, tasks=tasks, arch="aarch64",
               started_at=f"2026-12-02T10:0{i}:00Z",
               per_request=[{"task": t, "sample_id": s} for t in tasks for s in samples],
               totals={"requests": len(tasks) * len(samples), "generated_tokens": 100 * len(tasks) * len(samples),
                       "errors": 0, "by_stop_reason": {"stop": len(tasks) * len(samples)}},
               server_error=None, machine={"cpu": "Neoverse-N2"}, model_meta={"gguf_sha256": "a" * 64},
               shard={"index": i, "count": n, "tasks": tasks})
    return doc


def lay_out_shards(incoming, model, tasks, samples, n, present, base=None, wall_s=1000.0):
    """Unpack shard artifacts the way merge-multiple does: one folder."""
    for i in present:
        part = SH.split(tasks, n, i)
        for t in part:
            for s in samples:
                write(incoming / "candidates" / model / t / f"{s}.json", candidate(model, t, s))
        write(incoming / "gen" / model / "shards" / f"s{i}" / "generation.json",
              shard_doc(model, i, n, part, samples, wall_s + i, base))
        (incoming / "gen" / model / "shards" / f"s{i}" / "logs").mkdir()
        (incoming / "gen" / model / "shards" / f"s{i}" / "logs" / "server.log").write_text("log")


class FoldAndComplete(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.tasks_db = load_tasks(ROOT / "v3" / "tasks")
        self.tasks = sorted(self.tasks_db)[:5]
        self.samples = ["s0", "s1"]

    def tearDown(self):
        self.tmp.cleanup()

    def grade_present(self, incoming, grades, model):
        for f in sorted((incoming / "candidates" / model).rglob("*.json")):
            t, s = f.parent.name, f.stem
            write(grades / model / t / f"{s}.json",
                  grade(model, t, s, "pass", task_hash=self.tasks_db[t].hash))

    def test_missing_shard_makes_the_model_incomplete(self):
        model = "qwen35-4b"
        inc = self.root / "incoming"
        lay_out_shards(inc, model, self.tasks, self.samples, 3, present=[0, 2])
        report = SH.fold(inc)
        self.assertEqual(report[model]["shards_missing"], [1])
        g = load(inc / "gen" / model / "generation.json")
        self.assertEqual(g["shards_missing"], [1])
        self.assertEqual(g["tasks"], sorted(SH.split(self.tasks, 3, 0) + SH.split(self.tasks, 3, 2)))
        grades = self.root / "grades"
        self.grade_present(inc, grades, model)
        spec = {"models": [model], "tasks": self.tasks, "samples": self.samples}
        comp = CP.check(CP.expected_cells(spec), grades, self.tasks_db, EV_HASH)
        self.assertEqual(comp["complete_models"], [])
        missing = [r for r in comp["incomplete_models"][model] if r.startswith("missing grade")]
        self.assertEqual(len(missing), len(SH.split(self.tasks, 3, 1)) * len(self.samples))
        board = B.build(spec, comp, {"evaluator_hash": EV_HASH}, grades, inc / "candidates", inc / "gen")
        self.assertIn(model, board["incomplete"])
        self.assertTrue(any("generation shards missing: 1 of 3" in r
                            for r in board["incomplete"][model]["reasons"]))

        # Every shard present: complete, and the board ranks it.
        inc2 = self.root / "incoming2"
        lay_out_shards(inc2, model, self.tasks, self.samples, 3, present=[0, 1, 2])
        SH.fold(inc2)
        grades2 = self.root / "grades2"
        self.grade_present(inc2, grades2, model)
        comp2 = CP.check(CP.expected_cells(spec), grades2, self.tasks_db, EV_HASH)
        self.assertEqual(comp2["complete_models"], [model])
        board2 = B.build(spec, comp2, {"evaluator_hash": EV_HASH}, grades2, inc2 / "candidates", inc2 / "gen")
        self.assertNotIn(model, board2["incomplete"])

    def test_fold_rejects_odd_shards(self):
        inc = self.root / "incoming"
        lay_out_shards(inc, "m", self.tasks, self.samples, 2, present=[0, 1])
        # A shard that claims another count, and a folder that does not match its index.
        g = load(inc / "gen" / "m" / "shards" / "s1" / "generation.json")
        g["shard"]["count"] = 3
        write(inc / "gen" / "m" / "shards" / "s1" / "generation.json", g)
        shutil.copytree(inc / "gen" / "m" / "shards" / "s0", inc / "gen" / "m" / "shards" / "s5")
        rep = SH.fold(inc)["m"]
        self.assertEqual(rep["shards_missing"], [1])
        self.assertEqual(len(rep["problems"]), 2)
        # An unsharded model is left alone, and so is one with both layouts.
        write(inc / "gen" / "u" / "generation.json", {"model": "u"})
        lay_out_shards(inc, "both", self.tasks, self.samples, 2, present=[0])
        write(inc / "gen" / "both" / "generation.json", {"model": "both"})
        rep = SH.fold(inc)
        self.assertNotIn("u", rep)
        self.assertEqual(load(inc / "gen" / "both" / "generation.json"), {"model": "both"})

    def test_backfill_of_a_sharded_run(self):
        cfg = config("qwen35-4b-fresh")
        model = cfg["model"]
        samples = [f"s{i}" for i in range(cfg["samples"])]
        base = {"protocol": cfg["protocol"], "n_predict": cfg["n_predict_resolved"],
                "settings": {"sampler": cfg["sampler_resolved"], "reasoning": cfg["reasoning_resolved"]}}
        inc = self.root / "pub" / "incoming"
        lay_out_shards(inc, model, self.tasks, samples, 2, present=[0, 1], base=base, wall_s=500.0)
        with contextlib.redirect_stdout(io.StringIO()):
            SH.main(["fold", "--root", str(inc)])
        res = self.root / "pub" / "results"
        self.grade_present(inc, res / "grades", model)
        write(res / "expected.json", {"models": [model], "tasks": self.tasks, "samples": samples})
        write(res / "board" / "manifest.json", {"header": {"run_id": "777"}, "inputs": {"protocol": cfg["protocol"]}})
        run = self.root / "results" / "v3" / "777"
        copies, skipped = A.plan_copies(inc, res)
        for src, rel in copies:
            (run / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, run / rel)
        # The published layout is the one-model layout; shard folders are not published.
        self.assertTrue((run / "gen" / model / "generation.json").is_file())
        self.assertFalse((run / "gen" / model / "shards").exists())
        self.assertTrue(all(s.startswith(f"gen/{model}/shards/") for s in skipped))
        run_id, rows = L.backfill(run)
        self.assertEqual((run_id, len(rows)), ("777", len(self.tasks) * len(samples)))
        self.assertTrue(all(r["accepted"] for r in rows))
        self.assertTrue(all(r["config_id"] == "qwen35-4b-fresh" for r in rows))
        share = round((500.0 + 501.0) / (len(self.tasks) * len(samples)), 3)
        self.assertTrue(all(r["runner_seconds_share"] == share for r in rows))
        self.assertTrue(all(r["runner_arch"] == "arm64" for r in rows))
        self.assertEqual(rows[0]["timestamp"], "2026-12-02T10:00:00Z")

        # A missing shard shows up as missing rows, not a smaller suite.
        run2 = self.root / "results" / "v3" / "778"
        shutil.copytree(run, run2)
        for t in SH.split(self.tasks, 2, 1):
            shutil.rmtree(run2 / "candidates" / model / t)
            shutil.rmtree(run2 / "grades" / model / t)
        _, rows2 = L.backfill(run2)
        self.assertEqual(len(rows2), len(rows))
        self.assertEqual(sum(r["status"] == "missing" for r in rows2), len(SH.split(self.tasks, 2, 1)) * len(samples))


if __name__ == "__main__":
    unittest.main()
