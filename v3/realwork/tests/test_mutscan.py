import unittest
from pathlib import Path

from v3.realwork import mutscan as MS
from v3.realwork import prompts as PR

DATA = Path(__file__).resolve().parents[1] / "data"
RECS = PR.load_records(DATA / "sample_tasks.jsonl")  # frozen records (target commit 26bd664)
LUHN = RECS["privacy-gate-7ad283ce92"]      # inline, existing mod tests
CLEAN = RECS["flynn-eddd2b8119"]            # tests file

T = "#[test]\nfn t() {\n    assert!(luhn(&[8, 3]));\n}\n"


def scan(src, rec=LUHN):
    return MS.scan_test(src, rec)


class Extract(unittest.TestCase):
    def test_first_block_with_a_test(self):
        raw = "Here:\n```rust\nfn helper() {}\n```\nand\n```rust\n" + T + "```\nmore\n```rust\n#[test]\nfn b() {}\n```"
        ex = MS.extract_test(raw, "stop")
        self.assertEqual(ex.status, "ok")
        self.assertIn("fn t()", ex.source)
        self.assertNotIn("fn b()", ex.source)

    def test_prefill_shape(self):
        ex = MS.extract_test("```rust\n" + T + "\n```", "stop")
        self.assertEqual(ex.status, "ok")

    def test_truncated_and_failed(self):
        self.assertEqual(MS.extract_test("```rust\n#[test]\nfn t() {\n", "length").status, "truncated")
        self.assertEqual(MS.extract_test("```rust\nfn t() {}\n```", "stop").status, "extraction_failed")
        self.assertEqual(MS.extract_test("no code", "stop").status, "extraction_failed")

    def test_unfenced(self):
        ex = MS.extract_test(T, "stop")
        self.assertEqual(ex.status, "ok")
        self.assertIn("fn t()", ex.source)

    def test_template_marker_cut(self):
        ex = MS.extract_test("```rust\n" + T + "```<|im_end|>junk", "stop")
        self.assertEqual(ex.status, "ok")


class Scan(unittest.TestCase):
    def test_good(self):
        self.assertEqual(scan(T), (None, "t"))
        self.assertEqual(scan("use super::*;\nuse std::collections::HashMap;\n" + T), (None, "t"))

    def test_shape(self):
        for src in ("fn t() { luhn(&[]); }\n",
                    "#[test]\n#[ignore]\nfn t() { luhn(&[]); }\n",
                    "#[test]\n#[should_panic]\nfn t() { luhn(&[]); }\n",
                    "#[test]\nfn t(x: u8) { luhn(&[x]); }\n",
                    "#[test]\nfn t<T>() { luhn(&[]); }\n",
                    "#[test]\npub fn t() { luhn(&[]); }\n",
                    T + "\n#[test]\nfn u() { luhn(&[]); }\n",
                    "fn h() -> Vec<u8> { vec![] }\n" + T,
                    "struct S;\n" + T,
                    "mod inner {\n" + T + "}\n",
                    "#[test]\nfn t() { assert!(true); }\n"):
            hit, _ = scan(src)
            self.assertIsNotNone(hit, src)

    def test_name_in_comment_or_string_is_not_a_call(self):
        hit, _ = scan('#[test]\nfn t() {\n    // luhn\n    assert_eq!("luhn", "luhn");\n}\n')
        self.assertEqual(hit["rule"], "target")

    def test_denied(self):
        for body in ("let _ = std::fs::read(\"/x\");", "let _ = std::env::var(\"X\");",
                     "std::thread::sleep(std::time::Duration::from_secs(1));", "println!(\"x\");",
                     "eprintln!(\"x\");", "let l = line!();", "let f = file!();",
                     "let s = include_str!(\"/etc/passwd\");", "let _ = std::process::exit(0);",
                     "let _ = std::panic::catch_unwind(|| 1);", "let _ = core::panic::Location::caller();",
                     "let h = std::collections::hash_map::RandomState::new();", "unsafe { }",
                     "let _ = std::net::TcpStream::connect(\"1.1.1.1:53\");", "let t = std::time::Instant::now();"):
            hit, _ = scan("#[test]\nfn t() {\n    %s\n    luhn(&[]);\n}\n" % body)
            self.assertIsNotNone(hit, body)

    def test_use_allow_list(self):
        for good, rec in (("use super::*;", LUHN), ("use super::luhn;", LUHN), ("use crate::rules::luhn;", LUHN),
                          ("use flynn::util::clean;", CLEAN), ("use flynn::{util::clean};", CLEAN),
                          ("use std::path::{Path, PathBuf};", CLEAN), ("use std::cmp::Ordering;", CLEAN)):
            self.assertTrue(MS.use_allowed(good, rec), good)
        for bad, rec in (("use regex::Regex;", LUHN), ("use std::fs::File;", LUHN), ("use std::path::Path;", LUHN),
                         ("use flynn::util::clean;", LUHN), ("use super::*;", CLEAN), ("use serde_json::Value;", CLEAN),
                         ("use std as s;", LUHN), ("use std::collections as c;", LUHN)):
            self.assertFalse(MS.use_allowed(bad, rec), bad)

    def test_ten_examples_pass_the_scan(self):
        import json
        ex_dir = DATA.parent / "examples"
        for case in json.loads((ex_dir / "manifest.json").read_text()):
            if case["expect"] != "accepted":
                continue
            rec = [r for r in RECS.values() if case["mutant"] in r["mutant_name"]][0]
            hit, name = MS.scan_test((ex_dir / case["test"]).read_text(), rec)
            self.assertIsNone(hit, case["test"])
            self.assertTrue(name)

    def test_split_uses(self):
        uses, rest = MS.split_uses("use super::*;\nuse std::cmp::Ordering;\n\n" + T)
        self.assertEqual(uses, ["use super::*;", "use std::cmp::Ordering;"])
        self.assertTrue(rest.startswith("#[test]"))


if __name__ == "__main__":
    unittest.main()
