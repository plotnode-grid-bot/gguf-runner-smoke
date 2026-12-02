#!/usr/bin/env python3
"""Append one model's task results to the Actions step summary."""
import json
import os
import sys
from pathlib import Path

mid = sys.argv[1]
root = Path("results") / mid
rows = []
for grade in sorted(root.glob("*/grade.json")):
    rows.append(json.loads(grade.read_text()))
passed = sum(1 for row in rows if row.get("passed"))
lines = [f"### {mid}", "", f"- tasks passed: **{passed}/{len(rows)}**"]
for row in rows:
    if row.get("passed"):
        mark = "pass"
    else:
        mark = row.get("error") or f"{row.get('tests_passed')}/{row.get('tests_run')}"
    if row.get("repaired"):
        if row.get("attempt0_passed"):
            before = "pass"
        else:
            before = row.get("attempt0_error") or f"{row.get('attempt0_tests_passed')}/{row.get('attempt0_tests_run')}"
        mark = f"{before} → {mark}"
    extra = []
    if isinstance(row.get("elapsed_sec"), (int, float)):
        extra.append(f"{row['elapsed_sec']:.1f}s")
    if isinstance(row.get("gen_tps"), (int, float)):
        extra.append(f"{row['gen_tps']} t/s")
    suffix = f" ({', '.join(extra)})" if extra else ""
    lines.append(f"- `{row['task']}`: {mark}{suffix}")
lines.append("")
text = "\n".join(lines)
print(text)
summary = os.environ.get("GITHUB_STEP_SUMMARY")
if summary:
    with open(summary, "a", encoding="utf-8") as fh:
        fh.write(text)
