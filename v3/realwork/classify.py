#!/usr/bin/env python3
"""Rough classification of survivors from task records (JSONL).

Classes (heuristic, from the source text only; nothing is run):
  test_or_generated  the mutant sits in test, example, testkit or generated code
  needs_io           the function (or a same-file helper it calls) touches files,
                     processes, the environment or stdio, or is a CLI `main.rs` fn
  display_fmt        Display/Debug formatting; killable only by exact-text asserts
  pure               pure code a unit test can reach: the good tasks
A manual override file (JSON: {"<id>": "equivalent"}) marks mutants a person
has shown to be equivalent. usage: classify.py tasks.jsonl SRC_ROOT [overrides.json]
"""
import collections
import json
import os
import re
import sys

import extract_tasks as ex
import rustscan as rs


def classify(rec, io_fn_names=()):
    f = rec["features"]
    file = rec["file"]
    if rec.get("in_test_code") or re.search(r"(^|/)(tests|examples|testkit|benches)/", file) or "generated" in file:
        return "test_or_generated"
    if f["touches_io"] or f["in_main_rs"] or rec["function_short_name"] in io_fn_names:
        return "needs_io"
    src = rec["function_source"]
    if any(re.search(r"(?<![A-Za-z0-9_])" + re.escape(n) + r"\s*\(", src) for n in io_fn_names if n != rec["function_short_name"]):
        return "needs_io"
    if f["display_or_debug_fmt"]:
        return "display_fmt"
    return "pure"


def io_functions(src_root, relfile):
    """Names of all non-test fns in the file whose own source touches I/O."""
    with open(os.path.join(src_root, relfile), encoding="utf-8") as fh:
        text = fh.read()
    m = rs.mask(text)
    fns = [(it["name"], text[it["start"]:it["end"]]) for _o, it, t in rs.walk_functions(text, m) if not t]
    extra = [r"\.spawn\(", r"\.output\(", r"\.status\(\)", r"\bCommand\b"]
    names = {n for n, s in fns if any(re.search(p, s) for p in ex.IO_PATTERNS + extra)}
    changed = True
    while changed:  # a fn that calls an I/O fn of the same file is I/O too
        changed = False
        for n, s in fns:
            if n not in names and any(re.search(r"(?<![A-Za-z0-9_])" + re.escape(x) + r"\s*\(", s) for x in names):
                names.add(n)
                changed = True
    return names


def main(argv):
    with open(argv[1]) as fh:
        recs = [json.loads(l) for l in fh if l.strip()]
    src_root = argv[2]
    over = {}
    if len(argv) > 3:
        with open(argv[3]) as fh:
            over = json.load(fh)
    io_by_file = {r["file"]: io_functions(src_root, r["file"]) for r in recs}
    cnt = collections.Counter()
    for r in recs:
        c = over.get(r["id"]) or classify(r, io_by_file[r["file"]])
        r["class"] = c
        cnt[(r["package"], c)] += 1
    for k, v in sorted(cnt.items()):
        print(k, v)
    return recs


if __name__ == "__main__":
    main(sys.argv)
