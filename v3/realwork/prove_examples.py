#!/usr/bin/env python3
"""Run every hand-written example in examples/manifest.json through accept.py.
usage: prove_examples.py TASKS.jsonl WORKDIR TARGET_DIR   (WORKDIR = private copy of the project)"""
import json
import os
import sys

import accept

here = os.path.dirname(os.path.abspath(__file__))
tasks, work, tgt = sys.argv[1:4]
with open(tasks) as fh:
    recs = [json.loads(l) for l in fh if l.strip()]
with open(os.path.join(here, "examples", "manifest.json")) as fh:
    cases = json.load(fh)
bad = 0
for c in cases:
    hit = [r for r in recs if c["mutant"] in r["mutant_name"]]
    if len(hit) != 1:
        print("SKIP (no unique record):", c["mutant"])
        bad += 1
        continue
    with open(os.path.join(here, "examples", c["test"])) as fh:
        src = fh.read()
    v = accept.accept(hit[0], src, work, reps=5, timeout=300, target_dir=tgt)
    got = "accepted" if v["accepted"] else v["stage"]
    ok = got == c["expect"]
    bad += 0 if ok else 1
    print("%-5s %-22s %-26s -> %-20s %5.1fs  %s" % ("ok" if ok else "WRONG", c["test"], hit[0]["function_short_name"],
                                                    got, v["seconds"].get("total", 0), hit[0]["mutant_name"].split(": ", 1)[-1][:60]))
sys.exit(1 if bad else 0)
