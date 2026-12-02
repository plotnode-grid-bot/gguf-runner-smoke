"""Planner: picks with exploration, round planning, repair eligibility, shards, CLI outputs."""
import contextlib
import io
import json
import random
import tempfile
import unittest
from pathlib import Path

from v3.rounds import configs as C
from v3.rounds import planner as PL
from v3.rounds.tests.synth import make_round

LIB = C.load_all()


class Picks(unittest.TestCase):
    members = ["qwen35-4b-fresh", "qwen35-9b-fresh", "qwen35-9b-repair"]

    def test_no_exploration_walks_the_list(self):
        got = PL.picks(self.members, 6, 0.0, LIB.keys())
        self.assertEqual([p["config"] for p in got], self.members)
        self.assertTrue(all(p["picked_by"] == "set" and p["pick_probability"] == 1.0 for p in got))
        self.assertEqual(len(PL.picks(self.members, 2)), 2)

    def test_full_exploration_draws_outside_the_set(self):
        got = PL.picks(self.members, 6, 1.0, LIB.keys(), rng=random.Random(1))
        self.assertEqual(len(got), 3)
        chosen = [p["config"] for p in got]
        self.assertFalse(set(chosen) & set(self.members))
        self.assertEqual(len(set(chosen)), 3)
        pool = len(LIB) - len(self.members)
        self.assertEqual([p["pick_probability"] for p in got],
                         [round(1 / pool, 6), round(1 / (pool - 1), 6), round(1 / (pool - 2), 6)])
        self.assertTrue(all(p["picked_by"] == "explore" for p in got))

    def test_exploration_rate_and_probabilities(self):
        rng = random.Random(7)
        n_explore = 0
        for _ in range(2000):
            got = PL.picks(self.members, 1, 0.1, LIB.keys(), rng=rng)
            if got[0]["picked_by"] == "explore":
                n_explore += 1
            else:
                self.assertAlmostEqual(got[0]["pick_probability"], 0.9)
        self.assertTrue(140 < n_explore < 260, n_explore)

    def test_empty_pool_means_no_exploration(self):
        got = PL.picks(self.members, 6, 0.5, self.members)
        self.assertTrue(all(p["picked_by"] == "set" and p["pick_probability"] == 1.0 for p in got))

    def test_plan_run(self):
        run = PL.plan_run("", "qwen35-4b-fresh,qwen35-9b-fresh", "grid_walk,ring_ops", 6, 0.1)
        self.assertEqual(run["mode"], "configs")
        self.assertEqual(run["explore"], 0.0)  # explicit lists never explore
        self.assertTrue(all(p["picked_by"] == "benchmark" for p in run["picks"]))
        with self.assertRaises(ValueError):
            PL.plan_run("", "nope-fresh", "grid_walk", 6, 0.0)
        with self.assertRaises(ValueError):
            PL.plan_run("", "qwen35-4b-fresh", "not_a_task", 6, 0.0)
        with self.assertRaises(ValueError):
            PL.plan_run("write-function", "qwen35-4b-fresh", "grid_walk", 6, 0.0)
        with self.assertRaises(ValueError):
            PL.plan_run("", "qwen35-4b-fresh", "grid_walk", 7, 0.0)

    def test_plan_run_from_a_set_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "write-function.json").write_text(json.dumps({"version": 3, "sets": {
                "_all": {"configs": ["qwen35-9b-fresh", "qwen35-4b-fresh"]},
                "state-walk": {"configs": ["qwen35-4b-fresh"]}}}))
            run = PL.plan_run("write-function", "", "all", 6, 0.0, sets_dir=tmp)
            self.assertEqual([p["config"] for p in run["picks"]], ["qwen35-9b-fresh", "qwen35-4b-fresh"])
            self.assertEqual(run["set_version"], 3)
            run = PL.plan_run("write-function:state-walk", "", "grid_walk", 6, 0.0, sets_dir=tmp)
            self.assertEqual([p["config"] for p in run["picks"]], ["qwen35-4b-fresh"])
            with self.assertRaises(ValueError):
                PL.plan_run("write-function:nope", "", "grid_walk", 6, 0.0, sets_dir=tmp)

    def test_cli_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.txt"
            with contextlib.redirect_stdout(io.StringIO()) as shown:
                rc = PL.main(["plan-run", "--configs", "qwen35-4b-fresh,qwen35-9b-fresh,qwen35-9b-repair",
                              "--tasks", "grid_walk,ring_ops", "--max-rounds", "6", "--github-output", str(out)])
            self.assertEqual(rc, 0)
            kv = dict(line.split("=", 1) for line in out.read_text().splitlines())
            self.assertEqual(kv["n_rounds"], "3")
            self.assertEqual((kv["c1"], kv["c3"], kv["c4"]), ("qwen35-4b-fresh", "qwen35-9b-repair", ""))
            self.assertEqual(kv["b2"], "benchmark")
            self.assertEqual(json.loads(kv["tasks"]), ["grid_walk", "ring_ops"])
            self.assertTrue(kv["seed"].isdigit())
            self.assertNotIn(kv["seed"], shown.getvalue())


class Rounds(unittest.TestCase):
    def test_next_round_walks_and_stops(self):
        picks = PL.picks(["qwen35-4b-fresh", "qwen35-9b-fresh"], 6)
        tasks = ["a", "b", "c"]
        r1 = PL.next_round(picks, tasks, [], LIB)
        self.assertEqual((r1["round"], r1["config"], r1["attempted"]), (1, "qwen35-4b-fresh", tasks))
        r2 = PL.next_round(picks, tasks, [{"solved": ["a"]}], LIB)
        self.assertEqual((r2["round"], r2["attempted"]), (2, ["b", "c"]))
        self.assertEqual(PL.next_round(picks, tasks, [{"solved": ["a"]}, {"solved": ["b"]}], LIB),
                         {"done": "no configurations left"})
        self.assertEqual(PL.next_round(picks, tasks, [{"solved": ["a", "b", "c"]}], LIB),
                         {"done": "every task is solved"})

    def test_repair_round_takes_only_eligible_tasks(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_round(tmp, 1, "qwen35-4b-fresh", ["grid_walk", "ring_ops"],
                       {"grid_walk": ["compile_error", "wrong_answer", "wrong_answer", "wrong_answer"],
                        "ring_ops": ["wrong_answer"] * 4})
            picks = PL.picks(["qwen35-4b-fresh", "qwen35-9b-repair"], 6)
            r2 = PL.next_round(picks, ["grid_walk", "ring_ops"], [{"solved": []}], LIB, prev_root=tmp)
            self.assertEqual(r2["attempted"], ["grid_walk"])
            self.assertEqual(r2["skipped"], {"ring_ops": "no attempt failed to compile"})
            # Without earlier rounds a repair configuration has nothing to do.
            r1 = PL.next_round(PL.picks(["qwen35-9b-repair"], 6), ["grid_walk"], [], LIB)
            self.assertEqual(r1["attempted"], [])

    def test_prepare_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_round(tmp, 1, "qwen35-4b-fresh", ["grid_walk", "ring_ops", "sum_money"],
                       {t: ["compile_error"] * 4 for t in ("grid_walk", "ring_ops", "sum_money")})
            out, gh = Path(tmp) / "plan.json", Path(tmp) / "gh.txt"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = PL.main(["prepare", "--config", "qwen35-9b-repair", "--tasks", '["grid_walk","ring_ops","sum_money"]',
                              "--round", "2", "--shards", "2", "--prev", tmp, "--picked-by", "explore",
                              "--pick-probability", "0.02", "--out", str(out), "--github-output", str(gh)])
            self.assertEqual(rc, 0)
            kv = dict(line.split("=", 1) for line in gh.read_text().splitlines())
            self.assertEqual((kv["model"], kv["kind"], kv["samples"]), ("qwen35-9b", "repair", "2"))
            self.assertEqual(kv["runner_label"], "ubuntu-24.04-arm")
            self.assertEqual(json.loads(kv["shards"]), [0, 1])
            self.assertEqual(kv["attempted_count"], "3")
            plan = json.loads(out.read_text())
            self.assertEqual((plan["picked_by"], plan["pick_probability"]), ("explore", 0.02))

    def test_shards(self):
        tasks = ["a", "b", "c", "d", "e"]
        parts = [PL.shard(tasks, 2, i) for i in range(2)]
        self.assertEqual(parts, [["a", "c", "e"], ["b", "d"]])
        self.assertEqual(sorted(sum(parts, [])), tasks)
        with self.assertRaises(ValueError):
            PL.shard(tasks, 2, 2)
        plan = PL.prepare("qwen35-4b-fresh", ["a"], 1, 4)
        self.assertEqual(plan["shards"], [0])  # never more shards than tasks
        with contextlib.redirect_stdout(io.StringIO()) as out:
            PL.main(["shard", "--tasks", '["a","b","c"]', "--shards", "2", "--index", "1"])
        self.assertEqual(out.getvalue().strip(), "b")


if __name__ == "__main__":
    unittest.main()
