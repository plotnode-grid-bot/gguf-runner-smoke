import json
import tempfile
import unittest
from pathlib import Path

from v3.realwork import mutboard as MB
from v3.realwork import plan_mutants as PM
from v3.schema.mutant_grade import SCHEMA, STATUSES, validate_grade

DATA = Path(__file__).resolve().parents[1] / "data"


class Plan(unittest.TestCase):
    def test_default_pick(self):
        plan = PM.check("qwen35-9b,gpt-oss-20b,qwen35-4b", "16", "", "4", "arm64", "")
        self.assertEqual(len(plan["ids"]), 16)
        self.assertEqual(len(set(plan["ids"])), 16)
        self.assertEqual(plan["runner_label"], "ubuntu-24.04-arm")
        self.assertTrue(plan["pinned"])
        tri = {r["id"]: r for r in json.loads((DATA / "triage.json").read_text())["kept"]}
        pf = json.loads((DATA / "prefilter.json").read_text())
        dropped = {d["id"] for d in pf["dropped"]}
        pool = [r for r in tri.values() if PM.eligible(r) and r["id"] not in dropped]
        # quotas: half privacy-gate, a quarter flynn, a quarter sshsig; a shortfall is filled from the rest
        for pkg, share in PM.QUOTA:
            have = len({(r["file"], r["line"]) for r in pool if r["package"] == pkg})
            got = sum(1 for i in plan["ids"] if tri[i]["package"] == pkg)
            self.assertGreaterEqual(got, min(have, int(round(16 * share))), pkg)
        lines = [(tri[i]["file"], tri[i]["line"]) for i in plan["ids"]]
        self.assertEqual(len(lines), len(set(lines)))
        self.assertTrue(all(PM.eligible(tri[i]) for i in plan["ids"]))
        self.assertEqual(plan, PM.check("qwen35-9b,gpt-oss-20b,qwen35-4b", "16", "", "4", "arm64", ""))

    def test_proven_first(self):
        kept = [{"id": f"privacy-gate-{c}", "package": "privacy-gate", "file": f"{c}.rs", "line": 1, "fn_lines": 5,
                 "prompt_tokens": 500, "genre": "BinaryOperator", "proven_by": "t.rs" if c == "z" else None}
                for c in "abcz"]
        self.assertEqual(PM.select(kept, 2), ["privacy-gate-z", "privacy-gate-a"])

    def test_explicit_ids_and_errors(self):
        tri = json.loads((DATA / "triage.json").read_text())
        pf = json.loads((DATA / "prefilter.json").read_text())
        dropped = {d["id"] for d in pf["dropped"]}
        two = [k["id"] for k in tri["kept"] if k["id"] not in dropped][:2]
        plan = PM.check("qwen35-4b", "16", ",".join(two), "2", "x64", "")
        self.assertEqual(plan["ids"], two)
        equivalent = next(d["id"] for d in tri["dropped"] if d["reason"] == "equivalent")
        for args in (("nope", "16", "", "4", "arm64", ""), ("qwen35-4b", "0", "", "4", "arm64", ""),
                     ("qwen35-4b", "16", equivalent, "4", "arm64", ""),  # dropped as equivalent by triage
                     ("qwen35-4b", "16", "", "99", "arm64", ""), ("qwen35-4b", "16", "", "4", "riscv", ""),
                     ("qwen35-4b", "16", "", "4", "arm64", "main")):
            with self.assertRaises(ValueError, msg=args):
                PM.check(*args)

    def test_committed_prefilter_fits_the_data(self):
        pf = json.loads((DATA / "prefilter.json").read_text())
        tri = json.loads((DATA / "triage.json").read_text())
        target = json.loads((DATA / "target.json").read_text())
        self.assertEqual(PM.prefilter_problems(pf, tri["kept"], target), [])
        self.assertEqual(pf["counts"]["kept"] + pf["counts"]["unprovable"] + pf["counts"]["likely_equivalent"],
                         pf["counts"]["checked"])
        plan = PM.check("qwen35-4b", "16", "", "1", "arm64", "")
        self.assertFalse(set(plan["ids"]) & {d["id"] for d in pf["dropped"]})
        self.assertEqual(plan["prefilter"]["counts"], pf["counts"])
        for d in pf["dropped"]:
            self.assertIn(d["reason"], ("unprovable", "likely_equivalent"))
            self.assertTrue(d["detail"])

    def test_other_commit_is_flagged(self):
        plan = PM.check("qwen35-4b", "4", "", "1", "arm64", "a" * 40)
        self.assertFalse(plan["pinned"])


def grade(model, task, sid, status, codes=(), src="#[test]\nfn t() {}\n", reach="probe"):
    names = ["validate", "extract", "scan", "place", "build_original", "list", "run_original", "build_mutant",
             "run_mutant"] + (["build_probe", "run_probe"] if reach == "const_fn_demoted_probe" else []) + ["suite"]
    stages = [{"name": n, "ok": True, "wall_ms": 1} for n in names] if status == "accepted" \
        else [{"name": "validate", "ok": True}]
    g = {"schema": SCHEMA, "candidate": {"model": model, "task": task, "sample_id": sid, "raw_sha256": "0" * 64},
         "task": {"id": task}, "task_hash": "1" * 64, "evaluator_hash": "2" * 64, "target_commit": "3" * 40,
         "status": status, "detail": None, "stages": stages, "sources": {"extracted": src},
         "reach": reach if status == "accepted" else None, "rustc_codes": list(codes), "timing": {}}
    return validate_grade(g)


class Board(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, obj):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj))

    def test_build_and_assemble(self):
        tasks, samples = ["ta", "tb"], ["s0", "s1"]
        plan = {("A", "ta", "s0"): "accepted", ("A", "ta", "s1"): "compile_error",
                ("A", "tb", "s0"): "fails_on_original", ("A", "tb", "s1"): "accepted",
                ("B", "ta", "s0"): "does_not_kill", ("B", "ta", "s1"): "compile_error",
                ("B", "tb", "s0"): "infra"}
        codes = {("A", "ta", "s1"): ["E0425"], ("B", "ta", "s1"): ["E0603"]}
        for (m, t, s), st in plan.items():
            self.write(f"grades/{m}/{t}/{s}.json", grade(m, t, s, st, codes.get((m, t, s), ())))
            self.write(f"cand/{m}/{t}/{s}.json", {"model": m, "task": t, "sample_id": s, "stop_reason": "stop",
                                                   "tokens": {"generated": 100}})
        for m in ("A", "B"):
            self.write(f"gen/{m}/generation.json", {"wall_s": 1800, "configuration": m, "arch": "aarch64"})
        expected = {"models": ["A", "B"], "tasks": tasks, "samples": samples}
        board, acc = MB.build(self.root / "grades", self.root / "cand", self.root / "gen", expected, {})
        a = board["models"]["A"]
        self.assertEqual(a["pass_at"][1]["killed"], 1)
        self.assertEqual(a["pass_at"][2]["killed"], 2)
        self.assertEqual(a["accepted_tests"], 2)
        self.assertEqual(a["tokens_per_accepted_test"], 200)
        self.assertEqual(a["killed_per_gen_hour"], 4.0)
        self.assertEqual(a["error_classes"]["unknown_symbol"], 1)
        self.assertEqual(a["error_classes"]["wrong_assertion"], 1)
        self.assertEqual(board["models"]["B"]["error_classes"]["private_item"], 1)
        self.assertNotIn("A", board["incomplete"])
        self.assertIn("B", board["incomplete"])  # an infra grade and a missing one
        self.assertEqual(len(acc), 2)
        md = MB.render(board)
        self.assertIn("pass@2", md)
        self.assertIn("(incomplete)", md)
        # files on disk, then assemble
        out = self.root / "res"
        (out).mkdir()
        self.write("res/expected.json", expected)
        self.write("res/evaluation.json", {})
        rc = MB.main(["build", "--grades", str(self.root / "grades"), "--candidates", str(self.root / "cand"),
                      "--gen", str(self.root / "gen"), "--expected", str(out / "expected.json"),
                      "--evaluation", str(out / "evaluation.json"), "--out", str(out / "board")])
        self.assertEqual(rc, 0)
        (out / "grades").symlink_to(self.root / "grades")
        (out / "board" / "accepted" / "A" / "ta" / "evil name.rs.txt").write_text("x")
        inc = self.root / "inc"
        (inc / "candidates").mkdir(parents=True)
        dest = self.root / "dest"
        MB.main(["assemble", "--incoming", str(inc), "--results", str(out), "--dest", str(dest)])
        self.assertTrue((dest / "accepted" / "A" / "ta" / "s0.rs.txt").is_file())
        self.assertFalse((dest / "accepted" / "A" / "ta" / "evil name.rs.txt").exists())
        self.assertTrue((dest / "board.md").is_file())

    def test_not_checkable_counts_as_not_killed(self):
        tasks, samples = ["tc", "td"], ["s0", "s1"]
        plan = {("A", "tc", "s0"): ("accepted", "const_fn_demoted_probe"), ("A", "tc", "s1"): ("does_not_kill", None),
                ("A", "td", "s0"): ("not_checkable", None), ("A", "td", "s1"): ("not_checkable", None)}
        for (m, t, s), (st, reach) in plan.items():
            self.write(f"grades/{m}/{t}/{s}.json", grade(m, t, s, st, reach=reach))
            self.write(f"cand/{m}/{t}/{s}.json", {"model": m, "task": t, "sample_id": s, "stop_reason": "stop"})
        self.write("gen/A/generation.json", {"wall_s": 3600})
        board, _ = MB.build(self.root / "grades", self.root / "cand", self.root / "gen",
                            {"models": ["A"], "tasks": tasks, "samples": samples}, {})
        a = board["models"]["A"]
        self.assertEqual(a["pass_at"][2], {"killed": 1, "of": 2, "low": a["pass_at"][2]["low"],
                                           "high": a["pass_at"][2]["high"]})
        self.assertEqual(a["statuses"]["not_checkable"], 2)
        self.assertEqual(a["accepted_by_reach"], {"const_fn_demoted_probe": 1})
        self.assertNotIn("A", board["incomplete"])
        self.assertEqual(board["not_checkable"], {"td": ["A/s0", "A/s1"]})
        md = MB.render(board)
        self.assertIn("## Not checkable (counted as not killed)", md)
        self.assertIn("## Reach method of accepted tests", md)

    def test_board_shows_excluded_targets_per_package(self):
        evaluation = {"prepare": {"baseline": {
            "flynn": {"ok": True, "excluded": [], "kept": ["lib:flynn", "test:flynn"]},
            "privacy-gate": {"ok": True, "kept": ["lib:privacy_gate", "bin:privacy-gate"],
                             "excluded": [{"target": "test:cli", "failed": ["a", "b", "c"]}]}}}}
        board, _ = MB.build(self.root / "grades", self.root / "cand", self.root / "gen",
                            {"models": [], "tasks": [], "samples": ["s0"]}, evaluation)
        self.assertEqual(board["suite_excluded"]["flynn"]["excluded"], 0)
        pg = board["suite_excluded"]["privacy-gate"]
        self.assertEqual((pg["excluded"], pg["of"], pg["excluded_targets"]), (1, 3, ["test:cli"]))
        self.assertEqual(pg["failed_tests"], {"test:cli": 3})
        md = MB.render(board)
        self.assertIn("## Test targets excluded at baseline", md)
        self.assertIn("| privacy-gate | 1 / 3 | test:cli | lib:privacy_gate, bin:privacy-gate |", md)
        self.assertIn("| flynn | 0 / 2 | none |", md)

    def test_every_status_has_a_column(self):
        board = {"samples": ["s0"], "tasks": [], "models": {}, "incomplete": {}}
        md = MB.render(board)
        for s in STATUSES:
            self.assertIn(s, md)


if __name__ == "__main__":
    unittest.main()
