#!/usr/bin/env python3
"""Run accept.py on one hand-written example.
usage: run_example.py TASKS.jsonl MUTANT_NAME_SUBSTRING TEST_FILE WORKDIR TARGET_DIR"""
import json
import sys

import accept

tasks, sub, test, work, tgt = sys.argv[1:6]
with open(tasks) as fh:
    recs = [json.loads(l) for l in fh if l.strip()]
hit = [r for r in recs if sub in r["mutant_name"]]
if len(hit) != 1:
    sys.exit("need exactly one match, got %d" % len(hit))
with open(test) as fh:
    src = fh.read()
v = accept.accept(hit[0], src, work, reps=5, timeout=300, target_dir=tgt)
print(json.dumps({"mutant": hit[0]["mutant_name"], "test": test, "accepted": v["accepted"], "stage": v["stage"],
                  "reasons": [x[:200] for x in v["reasons"]], "seconds": v["seconds"]}))
