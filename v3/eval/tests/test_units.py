import json
import unittest

from v3.eval import checker_output, diagnostics
from v3.schema.candidate import CandidateError, validate_candidate

GOOD = {"model": "m", "task": "t", "sample_id": "s", "protocol": "p", "raw_completion": "x", "stop_reason": "stop"}


class CandidateSchema(unittest.TestCase):
    def test_minimal_and_extra_fields(self):
        rec = validate_candidate(dict(GOOD, passed=True, status="pass", tokens={"prompt": 1, "generated": 2, "x": 3}))
        self.assertNotIn("passed", rec)
        self.assertNotIn("status", rec)
        self.assertEqual(rec["tokens"], {"prompt": 1, "generated": 2})

    def test_rejections(self):
        bad = [
            dict(GOOD, model="../x"), dict(GOOD, task="a/b"), dict(GOOD, sample_id=""),
            dict(GOOD, raw_completion=None), dict(GOOD, raw_completion="x" * 200_001),
            dict(GOOD, stop_reason="eos"), dict(GOOD, seed=True), dict(GOOD, seed="1"),
            dict(GOOD, temperature="0"), dict(GOOD, tokens={"prompt": "1"}), dict(GOOD, gguf_sha256="xyz"),
            dict(GOOD, timings={"a": "slow"}), [GOOD],
        ]
        for rec in bad:
            with self.subTest(rec=str(rec)[:60]):
                with self.assertRaises(CandidateError):
                    validate_candidate(rec)
        for key in ("model", "raw_completion", "stop_reason"):
            rec = dict(GOOD)
            del rec[key]
            with self.assertRaises(CandidateError):
                validate_candidate(rec)


def line(nonce="n1", **over):
    r = {"task": "t", "mode": "hidden", "seed": 5, "cases_planned": 13, "cases_run": 13, "mismatches": 0,
         "panics": 0, "timed_out": False, "nonce": nonce, "failures": []}
    r.update(over)
    return "CHECKER_RESULT " + json.dumps(r)


class CheckerOutput(unittest.TestCase):
    def parse(self, out, cases=10):
        return checker_output.parse(out, "n1", "t", "hidden", 5, cases)

    def test_ok(self):
        r, why = self.parse("noise\n" + line() + "\n")
        self.assertIsNone(why)
        self.assertTrue(checker_output.passed(r))

    def test_forged_lines_ignored(self):
        out = line(nonce="guess") + "\n" + line(mismatches=2) + "\n" + line(nonce="") + "\n"
        r, _ = self.parse(out)
        self.assertEqual(r["mismatches"], 2)

    def test_marker_after_partial_line(self):
        r, _ = self.parse("candidate printed this" + line() + "\n")
        self.assertIsNotNone(r)

    def test_unusable(self):
        cases = ["", line(nonce="other"), line() + "\n" + line(), line(task="u"), line(mode="public"),
                 line(seed=6), line(cases_planned=5), line(cases_run=14), line(mismatches=-1),
                 line(timed_out="no"), line(mismatches=True), "CHECKER_RESULT {bad json"]
        for out in cases:
            with self.subTest(out=out[:80]):
                self.assertIsNone(self.parse(out)[0])

    def test_not_passed(self):
        for over in ({"mismatches": 1}, {"panics": 1}, {"timed_out": True}, {"cases_run": 12}):
            r, _ = self.parse(line(**over))
            self.assertFalse(checker_output.passed(r))

    def test_hidden_failures_redacted(self):
        r = {"failures": [{"index": 3, "input": "(1,2)", "got": "1", "want": "2"}]}
        self.assertEqual(checker_output.clean_failures(r, False), [{"index": 3}])
        self.assertEqual(checker_output.clean_failures(r, True)[0]["want"], "2")


def msg(level, text, files, code=None):
    return json.dumps({"reason": "compiler-message", "message": {
        "level": level, "message": text, "code": {"code": code} if code else None,
        "rendered": f"{level}: {text}\n --> {(files or [''])[0]}:1:1\n", "spans": [{"file_name": f} for f in files],
        "children": []}})


class Diagnostics(unittest.TestCase):
    def test_filter_order_and_paths(self):
        out = "\n".join([
            msg("warning", "unused variable", ["candidate/src/lib.rs"]),
            msg("error", "mismatched types", ["/work/candidate/src/lib.rs"], "E0308"),
            msg("error", "secret in reference", ["reference/src/lib.rs"], "E0425"),
            msg("error", "driver call", ["checker/src/driver.rs"], "E0061"),
            msg("error", "aborting due to 1 previous error", []),
        ])
        s = diagnostics.summarize(out, "/tmp/ws")
        self.assertEqual(s["codes"], ["E0061", "E0308", "E0425"])
        self.assertLess(s["text"].index("mismatched"), s["text"].index("unused"))
        self.assertNotIn("reference", s["text"])
        self.assertNotIn("driver", s["text"])
        self.assertNotIn("/work/", s["text"])
        self.assertIn("src/lib.rs", s["text"])

    def test_cap(self):
        out = "\n".join(msg("error", "x" * 500, ["candidate/src/lib.rs"]) for _ in range(20))
        self.assertLessEqual(len(diagnostics.summarize(out)["text"]), diagnostics.DIAG_CAP + 40)


if __name__ == "__main__":
    unittest.main()
