"""Board on synthetic grades, candidates and generation files."""
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from v3.board import assemble, build_board as B

PASS_STAGES = [{"name": n, "ok": True} for n in
               ("validate", "extract", "scan", "build_runner", "judge", "run_public", "run_hidden")]


def grade(model, task, sid, status):
    return {
        "schema": "v3-grade-1",
        "candidate": {"model": model, "task": task, "sample_id": sid, "protocol": "v3-whole-fn-1",
                      "run_id": "1", "raw_sha256": "b" * 64},
        "task_version": 1, "task_hash": "c" * 64, "evaluator_hash": "e" * 64,
        "status": status, "detail": None,
        "stages": PASS_STAGES if status == "pass" else [{"name": "validate", "ok": True}],
        "sources": {"extracted": None, "fixed": None}, "rustc_codes": [], "diagnostics": None,
        "seed": 7, "cases": 10, "timing": {},
    }


def candidate(model, task, sid, stop="stop", generated=100):
    return {"model": model, "task": task, "sample_id": sid, "protocol": "v3-whole-fn-1",
            "raw_completion": "```rust\nfn x() {}\n```", "stop_reason": stop,
            "temperature": 0.0 if sid == "s0" else 0.7, "seed": 1, "tokens": {"prompt": 10, "generated": generated}}


def put(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj))


class Fixture:
    """Writes grades, candidates and generation files for a pass pattern.

    pattern[model][task] is a string of samples: "P" pass, "W" wrong answer,
    "T" truncated (and stop_reason length), "-" missing grade, "E" generation
    error (stop_reason error, graded extraction_failed).
    """

    def __init__(self, root, pattern, samples=("s0", "s1", "s2"), wall_s=1800):
        self.root = Path(root)
        self.grades = self.root / "grades"
        self.cands = self.root / "cands"
        self.gen = self.root / "gen"
        models = list(pattern)
        tasks = list(next(iter(pattern.values())))
        self.expected = {"models": models, "tasks": tasks, "samples": list(samples)}
        complete, incomplete = [], {}
        for m, rows in pattern.items():
            for t, marks in rows.items():
                for sid, mark in zip(samples, marks):
                    if mark == "-":
                        incomplete.setdefault(m, []).append(f"missing grade {m}/{t}/{sid}")
                        continue
                    status = {"P": "pass", "W": "wrong_answer", "T": "truncated", "E": "extraction_failed"}[mark]
                    put(self.grades / m / t / f"{sid}.json", grade(m, t, sid, status))
                    stop = {"T": "length", "E": "error"}.get(mark, "stop")
                    put(self.cands / m / t / f"{sid}.json", candidate(m, t, sid, stop))
            if m not in incomplete:
                complete.append(m)
            put(self.gen / m / "generation.json", {
                "wall_s": wall_s, "model_meta": {"gguf_sha256": "d" * 64},
                "machine": {"cpu": "AMD EPYC | test"}, "server": {"build": {"build": "12904", "commit": "b7a59f3f5"}},
                "arch": "aarch64", "configuration": f"{m} / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0"})
        self.completeness = {"ok": not incomplete, "evaluator_hash": "e" * 64, "complete_models": complete,
                             "incomplete_models": incomplete, "errors": []}
        self.evaluation = {"evaluator_hash": "e" * 64, "seed": 424242, "cases": None,
                           "task_hashes": {t: "c" * 64 for t in tasks}}

    def build(self):
        return B.build(self.expected, self.completeness, self.evaluation, self.grades, self.cands, self.gen,
                       run_id="99", sha="f" * 40, catalog={"suite_hash": "a" * 64,
                                                            "tasks": [{"id": t, "task_hash": "c" * 64}
                                                                      for t in self.expected["tasks"]]})


class BoardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def small(self):
        return Fixture(self.tmp.name, {
            "alpha": {"t1": "PPP", "t2": "WPW", "t3": "WWW", "t4": "PWW"},
            "beta": {"t1": "PPP", "t2": "WWW", "t3": "WWP", "t4": "TTW"},
            "gamma": {"t1": "WWW", "t2": "WWW", "t3": "WWW", "t4": "WWW"},
            "delta": {"t1": "PP-", "t2": "PPP", "t3": "PPP", "t4": "PPP"},
            "eps": {"t1": "PPP", "t2": "PPE", "t3": "PPP", "t4": "PPP"},
        })

    def test_metrics(self):
        board = self.small().build()
        a = board["models"]["alpha"]
        self.assertEqual(a["pass_at_1"]["x"], 2)       # t1, t4 at s0
        self.assertEqual(a["pass_at_1"]["n"], 4)
        self.assertEqual(a["pass_at_1"]["sample"], "s0")
        self.assertEqual([a["pass_at_k"][k]["x"] for k in ("1", "2", "3")], [2, 3, 3])
        self.assertEqual(a["mean_pass_rate"]["x"], 5)
        self.assertEqual(a["mean_pass_rate"]["n"], 12)
        self.assertAlmostEqual(a["pass_at_1"]["low"], 0.15, places=2)
        self.assertEqual(a["solved_per_gen_hour"], 6.0)  # 3 tasks in half an hour
        self.assertEqual(a["gen_tokens_per_solved"], 400.0)
        self.assertEqual(a["gen_tokens_per_second"], round(1200 / 1800, 2))
        self.assertEqual(a["configuration"], "alpha / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0")
        b = board["models"]["beta"]
        self.assertEqual(b["token_cap_share"]["x"], 2)
        self.assertEqual(b["status_counts"]["truncated"], 2)
        self.assertEqual(board["matrix"]["alpha"]["t2"], {"passed": 1, "run": 3})

    def test_ranking_and_incomplete(self):
        board = self.small().build()
        self.assertEqual([r["model"] for r in board["ranking"]], ["alpha", "beta", "gamma"])
        self.assertEqual(set(board["incomplete"]), {"delta", "eps"})
        self.assertIn("generation errors", " ".join(board["incomplete"]["eps"]["reasons"]))
        self.assertIn("missing grade", " ".join(board["incomplete"]["delta"]["reasons"]))
        vs = board["ranking"][0]["vs_next"]
        self.assertEqual((vs["a_only"], vs["b_only"]), (2, 1))  # alpha adds t2, t4; beta adds t3
        self.assertEqual(vs["verdict"], "not separable")
        md = B.render_md(board)
        self.assertIn("not separable from beta", md)
        self.assertIn("## Incomplete models (not ranked)", md)
        self.assertNotIn("| delta |", md.split("## Incomplete")[0])
        self.assertIn("424242", md)
        self.assertNotIn("AMD EPYC | test", md)     # pipes in data cannot break the table
        self.assertIn("| alpha | alpha / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0 |", md)
        self.assertIn("1. alpha: alpha / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0", md)
        self.assertIn("| aarch64 |", md)
        self.assertIn("generated tokens per second", md)
        self.assertEqual(board["header"]["models"]["alpha"]["arch"], "aarch64")

    def test_adds_and_greedy(self):
        board = self.small().build()
        self.assertEqual(board["adds"]["alpha"]["beta"], ["t2", "t4"])
        self.assertEqual(board["adds"]["beta"]["alpha"], ["t3"])
        self.assertEqual(board["adds"]["gamma"]["alpha"], [])
        greedy = board["greedy"]
        self.assertEqual([g["model"] for g in greedy], ["alpha", "beta", "gamma"])
        self.assertEqual([g["adds"] for g in greedy], [3, 1, 0])
        self.assertEqual(greedy[-1]["covered_after"], 4)

    def test_separable_pair(self):
        tasks = {f"t{i}": "P" for i in range(12)}
        fx = Fixture(self.tmp.name, {"strong": dict(tasks), "weak": {t: "W" for t in tasks}}, samples=("s0",))
        board = fx.build()
        vs = board["ranking"][0]["vs_next"]
        self.assertEqual(vs["verdict"], "separable")
        self.assertAlmostEqual(vs["p_value"], 2 / 4096, places=6)
        self.assertIn("separable from weak", B.render_md(board))
        self.assertNotIn("not separable", B.render_md(board))

    def test_suite_hash_is_checked_against_catalog(self):
        fx = self.small()
        repo = Path(__file__).resolve().parents[3]
        catalog = json.loads((repo / "v3" / "tasks" / "catalog.json").read_text())
        board = B.build(fx.expected, fx.completeness, fx.evaluation, fx.grades, fx.cands, fx.gen,
                        catalog=catalog, tasks_dir=repo / "v3" / "tasks")
        self.assertEqual(board["header"]["catalog_check"], "matches catalog.json")
        self.assertEqual(board["header"]["suite_hash"], catalog["suite_hash"])
        stale = dict(catalog, suite_hash="0" * 64)
        board = B.build(fx.expected, fx.completeness, fx.evaluation, fx.grades, fx.cands, fx.gen,
                        catalog=stale, tasks_dir=repo / "v3" / "tasks")
        self.assertEqual(board["header"]["catalog_check"], "differs from catalog.json")

    def test_no_completeness_report_ranks_nobody(self):
        fx = self.small()
        board = B.build(fx.expected, None, fx.evaluation, fx.grades, fx.cands, fx.gen)
        self.assertEqual(board["ranking"], [])
        self.assertEqual(len(board["incomplete"]), 5)

    def test_cli_build_and_compare(self):
        fx = self.small()
        root = Path(self.tmp.name)
        for name, obj in (("expected.json", fx.expected), ("completeness.json", fx.completeness),
                          ("evaluation.json", fx.evaluation)):
            put(root / name, obj)
        with contextlib.redirect_stdout(io.StringIO()):
            rc = B.main(["build", "--grades", str(fx.grades), "--candidates", str(fx.cands), "--gen", str(fx.gen),
                         "--expected", str(root / "expected.json"), "--completeness", str(root / "completeness.json"),
                         "--evaluation", str(root / "evaluation.json"), "--out", str(root / "board"),
                         "--run-id", "5", "--sha", "abc", "--inputs", '{"samples": "3"}'])
        self.assertEqual(rc, 0)
        for name in ("board.json", "board.md", "manifest.json"):
            self.assertTrue((root / "board" / name).is_file())
        manifest = json.loads((root / "board" / "manifest.json").read_text())
        self.assertEqual(manifest["inputs"], {"samples": "3"})
        self.assertEqual(manifest["header"]["hidden_seed"], 424242)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            B.main(["compare", "--grades", str(fx.grades), "--expected", str(root / "expected.json"),
                    "--a", "alpha", "--b", "beta", "--k", "1"])
        res = json.loads(out.getvalue())
        self.assertEqual((res["a_only"], res["b_only"], res["k"]), (1, 0, 1))  # t4 only, at s0
        self.assertAlmostEqual(res["p_value"], 1.0)


class AssembleTest(unittest.TestCase):
    def test_only_expected_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inc, res, dest = root / "in", root / "res", root / "dest"
            put(inc / "candidates" / "m" / "t" / "s0.json", {})
            put(inc / "candidates" / "m" / "t" / "notes.txt", {})
            put(inc / "candidates" / "m" / "x.json", {})
            put(inc / "gen" / "m" / "generation.json", {})
            put(inc / "gen" / "m" / "prompts" / "t.txt", {})
            put(inc / "gen" / "m" / "logs" / "llama-server.log", {})
            os.symlink("/etc/passwd", inc / "candidates" / "m" / "t" / "s1.json")
            put(res / "grades" / "m" / "t" / "s0.json", {})
            put(res / "evaluation.json", {})
            put(res / "board" / "board.md", {})
            with contextlib.redirect_stdout(io.StringIO()):
                assemble.main(["--incoming", str(inc), "--results", str(res), "--dest", str(dest)])
            got = sorted(p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file())
            self.assertEqual(got, ["board.md", "candidates/m/t/s0.json", "evaluation.json",
                                   "gen/m/generation.json", "gen/m/prompts/t.txt", "grades/m/t/s0.json"])


if __name__ == "__main__":
    unittest.main()
