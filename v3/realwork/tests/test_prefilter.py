"""The trusted pre-filter: signature parsing, pools, harness text, and real cargo runs on tiny crates."""
import difflib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from v3.realwork import plan_mutants as PM
from v3.realwork import prefilter as P
from v3.realwork.tests import mkfixture as FX
import extract_tasks as ex  # noqa: E402  (flat module through v3.realwork)
import fixture  # noqa: E402

# A crate with one killable mutant, one equivalent mutant (as luhn: after
# doubling the value is even, so `> 9` and `>= 9` agree) and one mutant the
# harness cannot drive (a method with self).
EQ_LIB = '''pub fn digit_sum(d: &[u8]) -> u32 {
    let mut s = 0;
    for (i, &v) in d.iter().enumerate() {
        let mut v = (v % 10) as u32;
        if i % 2 == 1 {
            v *= 2;
            if v > 9 {
                v -= 9;
            }
        }
        s += v;
    }
    s
}

pub struct Bag {
    pub n: u32,
}

impl Bag {
    pub fn count(&self) -> u32 {
        self.n + 1
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn empty_is_zero() {
        assert_eq!(digit_sum(&[]), 0);
        assert_eq!(Bag { n: 1 }.count(), 2);
    }
}
'''
EQ_MUTANTS = {
    "equivalent": ("            if v > 9 {", "            if v >= 9 {"),
    "killable": ("                v -= 9;", "                v += 9;"),
    "method_self": ("        self.n + 1", "        self.n * 1"),
}


def eq_project(root):
    root = Path(root)
    (root / "src").mkdir(parents=True)
    (root / "Cargo.toml").write_text(fixture.CARGO.replace('name = "tiny"', 'name = "eqfix"'))
    (root / "Cargo.lock").write_text(FX.LOCK.replace('name = "tiny"', 'name = "eqfix"'))
    (root / "src" / "lib.rs").write_text(EQ_LIB)
    FX.git(root, "init", "-q", "-b", "main")
    FX.git(root, "add", "-A")
    FX.git(root, "commit", "-q", "-m", "init")
    recs = {}
    for name, (old, new) in EQ_MUTANTS.items():
        assert EQ_LIB.count(old) == 1
        diff = "".join(difflib.unified_diff(EQ_LIB.splitlines(True), EQ_LIB.replace(old, new).splitlines(True),
                                            "src/lib.rs", "mutated", n=3))
        line = EQ_LIB[:EQ_LIB.index(old)].count("\n") + 1
        mutant = {"name": f"src/lib.rs:{line}:1: {name}", "package": "eqfix", "file": "src/lib.rs",
                  "span": {"start": {"line": line, "column": 1}}, "function": {}, "genre": "BinaryOperator"}
        rec = ex.make_record(mutant, diff, str(root), {})
        rec["id"] = "eqfix-" + name
        recs[rec["id"]] = rec
    return recs


def rec_for(src, owner=None, examples=()):
    return {"function_source": src, "function_owner": owner, "siblings": [],
            "context": {"examples": list(examples)}}


class Units(unittest.TestCase):
    def test_drivable_signatures(self):
        ok = {
            "pub fn luhn(d: &[u8]) -> bool {\n    true\n}": [("bytes", "&[u8]")],
            "fn ipv4_allowed(o: [u8; 4]) -> bool {\n    true\n}": [("u8array", 4)],
            "/// doc\npub fn clean(s: &str, max: usize) -> String {\n    s.into()\n}": [("str", "&str"),
                                                                                       ("int", "usize")],
            "fn civil_from_days(z: i64) -> (i64, i64, i64) {\n    (z, z, z)\n}": [("int", "i64")],
            "pub fn hits(changed: &[&str], protected: &[String]) -> Vec<String> {\n    vec![]\n}":
                [("strs", "&[&str]"), ("strs", "&[String]")],
            "fn short<'a>(sha: &'a str) -> &'a str {\n    sha\n}": [("str", "&str")],
            "fn ifd(mut off: usize, depth: u8) -> Option<()> {\n    None\n}": [("int", "usize"), ("int", "u8")],
        }
        for src, kinds in ok.items():
            call, got, why = P.drivable(rec_for(src))
            self.assertIsNone(why, src)
            self.assertEqual(got, kinds, src)
        bad = {
            "pub fn is_empty(&self) -> bool {\n    true\n}": "self",
            "fn png(b: &[u8], f: &mut Flags) -> Option<()> {\n    None\n}": "not drivable",
            "fn g<T: Copy>(t: T) -> T {\n    t\n}": "generic",
            "pub unsafe fn u(a: u8) -> u8 {\n    a\n}": "unsafe",
            "fn render(m: &Manifest) -> String {\n    String::new()\n}": "not drivable",
        }
        for src, why in bad.items():
            self.assertIn(why, P.drivable(rec_for(src))[2], src)
        self.assertEqual(P.drivable(rec_for("pub fn parse(text: &str) -> u8 {\n    0\n}", owner="AllowedSigners"))[0],
                         "AllowedSigners::parse")
        self.assertIn("owner", P.drivable(rec_for("fn f(a: u8) -> u8 {\n    a\n}", owner="<T> Wrap<T>"))[2])

    def test_literals(self):
        ints, strs, bstrs, chars = P.literals('fn f() { let a = 0x1F + 1_000u32; g("a\\"b", b"zz", \'q\', b\'y\'); }'
                                              ' // 777 "c"\n')
        self.assertIn(31, ints)
        self.assertIn(1000, ints)
        self.assertIn(ord("y"), ints)
        self.assertNotIn(777, ints)
        self.assertEqual(strs, ['a"b'])
        self.assertEqual(bstrs, ["zz"])
        self.assertEqual(chars, ["q"])

    def test_pools_are_deterministic_and_use_the_source(self):
        rec = rec_for("fn f(s: &str, n: u8) -> bool {\n    s == \"2024-04-30\" && n > 200\n}",
                      examples=['#[test]\nfn t() { assert!(f("abc", 7)); }'])
        kinds = P.drivable(rec)[1]
        a, b = P.pools(rec, kinds), P.pools(rec, kinds)
        self.assertEqual(a, b)
        strs, ints = a[0][2], a[1][2]
        for s in ("2024-04-30", "2024-04-31", "abc", ""):
            self.assertIn(s, strs)
        for v in (199, 200, 201, 255, 0):
            self.assertIn(v, ints)
        self.assertNotIn(256, ints)

    def test_harness_has_no_mutant_dependent_text(self):
        rec = rec_for("fn f(s: &str) -> usize {\n    s.len()\n}")
        call, kinds, _ = P.drivable(rec)
        h = P.harness(call, kinds, P.pools(rec, kinds), 100)
        self.assertIn("mod mk_diff_harness", h)
        self.assertIn("#[cfg(test)]", h)
        self.assertEqual(h, P.harness(call, kinds, P.pools(rec, kinds), 100))

    def test_rust_string_escapes(self):
        self.assertEqual(P.rs_str('a"\\\né'), '"a\\"\\\\\\u{a}\\u{e9}"')

    def test_report_counts(self):
        entries = [{"id": "a", "reach": "unprovable", "drop": "unprovable", "detail": "x"},
                   {"id": "b", "reach": "probe", "differential": {"result": "no_difference"},
                    "label": "likely_equivalent", "drop": "likely_equivalent", "detail": "y"},
                   {"id": "c", "reach": "probe", "differential": {"result": "differs"}, "label": "differs"},
                   {"id": "d", "reach": "const_fn_demoted_probe", "differential": {"result": "not_drivable"},
                    "label": "survived_the_suite"}]
        r = P.report(entries, "c" * 40)
        self.assertEqual(r["counts"]["unprovable"], 1)
        self.assertEqual(r["counts"]["likely_equivalent"], 1)
        self.assertEqual(r["counts"]["kept"], 2)
        self.assertEqual(r["counts"]["differential"], {"differs": 1, "no_difference": 1, "insensitive": 0,
                                                       "sensitivity_unchecked": 0,
                                                       "not_drivable": 1})
        self.assertEqual([d["id"] for d in r["dropped"]], ["a", "b"])


class PlanUsesPrefilter(unittest.TestCase):
    def setUp(self):
        self.kept = [{"id": f"privacy-gate-{i}", "package": "privacy-gate", "file": f"f{i}.rs", "line": 1,
                      "fn_lines": 5, "prompt_tokens": 500, "genre": "BinaryOperator", "proven_by": None}
                     for i in range(6)]
        self.triage = {"kept": self.kept}
        self.target = {"commit": "a" * 40, "repo": "o/r"}

    def pf(self, dropped=(), commit="a" * 40, ids=None):
        entries = [{"id": k["id"]} for k in self.kept if ids is None or k["id"] in ids]
        return {"commit": commit, "method": {"reach": "r", "equivalence": "e"}, "counts": {"checked": len(entries)},
                "dropped": [{"id": d, "reason": "likely_equivalent", "detail": "x"} for d in dropped],
                "entries": entries}

    def plan(self, **kw):
        args = dict(models="qwen35-4b", count="4", ids="", samples="1", runner="arm64", commit="")
        pf = kw.pop("prefilter")
        args.update(kw)
        return PM.check(args["models"], args["count"], args["ids"], args["samples"], args["runner"], args["commit"],
                        triage=self.triage, target=self.target, prefilter=pf)

    def test_drops_are_not_picked_and_recorded(self):
        plan = self.plan(prefilter=self.pf(dropped=["privacy-gate-0", "privacy-gate-2"]))
        self.assertNotIn("privacy-gate-0", plan["ids"])
        self.assertNotIn("privacy-gate-2", plan["ids"])
        self.assertEqual(len(plan["ids"]), 4)
        self.assertEqual(plan["prefilter"]["dropped"], ["privacy-gate-0", "privacy-gate-2"])
        self.assertIn("method", plan["prefilter"])
        self.assertIn("counts", plan["prefilter"])

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "dropped by the pre-filter"):
            self.plan(prefilter=self.pf(dropped=["privacy-gate-1"]), ids="privacy-gate-1")
        with self.assertRaisesRegex(ValueError, "pinned commit"):
            self.plan(prefilter=self.pf(commit="b" * 40))
        with self.assertRaisesRegex(ValueError, "not checked by the pre-filter"):
            self.plan(prefilter=self.pf(ids={"privacy-gate-0"}))


def have_cargo_mutants():
    """True when `cargo mutants --list` can actually be run on this machine."""
    try:
        r = subprocess.run(["cargo", "mutants", "--version"], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0


class SensitivityUnchecked(unittest.TestCase):
    """A missing cargo-mutants must read as "not measured", never as "not sensitive"."""

    def test_listing_failure_gets_its_own_result_and_is_never_dropped(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        root = tmp / "eqfix"
        eq = eq_project(root)
        pf = P.Prefilter({}, root, tmp / "target", cases=500, timeout=300)

        def unavailable(workdir, rec, cache):
            raise P.ListingUnavailable("cargo mutants --list exited 101: no such subcommand")

        with mock.patch.object(P, "same_line_mutants", unavailable):
            entry = pf.one(eq["eqfix-equivalent"], None)

        diff = entry["differential"]
        self.assertEqual(diff["result"], "sensitivity_unchecked")
        self.assertIn("no such subcommand", diff["why"])
        # The old behaviour called this "insensitive", which claimed a measurement
        # that was never made.
        self.assertNotEqual(diff["result"], "insensitive")
        # An unmade measurement never drops a mutant.
        self.assertNotIn("drop", entry)
        self.assertEqual(entry["label"], "survived_the_suite")


class EndToEnd(unittest.TestCase):
    """Real cargo runs: a killable, an equivalent and an unprovable mutant."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.eq_root = Path(cls.tmp) / "eqfix"
        cls.eq = eq_project(cls.eq_root)
        cls.const_root = Path(cls.tmp) / "constfn"
        cls.const = FX.make_const_target(cls.const_root)[0]
        cls.target = Path(cls.tmp) / "target"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def pf(self, root):
        return P.Prefilter({}, root, self.target, cases=5000, timeout=300)

    @unittest.skipUnless(have_cargo_mutants(),
                         "needs cargo-mutants: the sensitivity check calls `cargo mutants --list`")
    def test_equivalent_killable_and_suite(self):
        before = (self.eq_root / "src" / "lib.rs").read_text()
        pf = self.pf(self.eq_root)
        e = pf.one(self.eq["eqfix-equivalent"], None)
        self.assertEqual(e["reach"], "probe")
        self.assertEqual(e["differential"]["result"], "no_difference", e)
        # the same inputs tell apart the other mutants of that line
        self.assertEqual(sorted(e["differential"]["sensitive_to"]),
                         ["replace > with < in digit_sum", "replace > with == in digit_sum"])
        self.assertTrue(e["suite_passes_on_mutant"])
        self.assertEqual(e["drop"], "likely_equivalent")
        e = pf.one(self.eq["eqfix-killable"], None)
        self.assertEqual(e["differential"]["result"], "differs", e)
        self.assertNotIn("drop", e)
        self.assertIsInstance(e["differential"]["witness_case"], int)
        self.assertNotIn("witness", e["differential"])
        # a hand-proven mutant is never dropped, even when the method finds nothing
        e = pf.one(self.eq["eqfix-equivalent"], "proof.rs")
        self.assertNotIn("drop", e)
        self.assertTrue(e["method_miss"])
        # a method with self cannot be driven: kept with the old label
        e = pf.one(self.eq["eqfix-method_self"], None)
        self.assertEqual(e["differential"]["result"], "not_drivable")
        self.assertEqual(e["label"], "survived_the_suite")
        self.assertNotIn("drop", e)
        self.assertEqual((self.eq_root / "src" / "lib.rs").read_text(), before, "source restored")

    def test_unprovable_const_fn_is_dropped(self):
        pf = self.pf(self.const_root)
        e = pf.one(self.const["constfn-scale"], None)
        self.assertEqual(e["reach"], "unprovable")
        self.assertEqual(e["drop"], "unprovable")
        e = pf.one(self.const["constfn-is_big"], None)
        self.assertEqual(e["reach"], "const_fn_demoted_probe")
        self.assertEqual(e["differential"]["result"], "differs")
        self.assertNotIn("drop", e)


if __name__ == "__main__":
    unittest.main()
