#!/usr/bin/env python3
"""Fail-closed completeness check, run before anything is published.

    python3 -m v3.eval.complete --expected FILE --grades DIR --tasks DIR \
        [--evaluator-hash H] [--out FILE]

FILE is JSON, either {"models": [...], "tasks": [...], "samples": [...]}
(the full cross product) or {"cells": [[model, task, sample_id], ...]}.

A model is "complete" only when every expected cell has exactly one valid
grade at grades/<model>/<task>/<sample_id>.json, whose identity matches its
path, whose status is not infra, whose task hash and version match the tasks
dir, and whose evaluator hash is the one hash shared by all grades. Anything
else makes the model "incomplete", and an incomplete model must be left out
of any ranking. infra cells make a model incomplete, not failed.

Global problems (stray files, unknown models or tasks, more than one
evaluator hash) are listed under "errors" and also mark every affected model
incomplete. Exit status is 0 only when there are no errors and every model is
complete.
"""
import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.eval.evaluate import load_tasks  # noqa: E402
from v3.schema.grade import GradeError, validate_grade  # noqa: E402


def expected_cells(spec):
    if "cells" in spec:
        cells = {tuple(c) for c in spec["cells"]}
    else:
        cells = {(m, t, s) for m in spec["models"] for t in spec["tasks"] for s in spec["samples"]}
    if not all(len(c) == 3 and all(isinstance(x, str) for x in c) for c in cells):
        raise ValueError("expected cells must be [model, task, sample_id] strings")
    return cells


def check(cells, grades_dir: Path, tasks, want_hash=None):
    models = sorted({c[0] for c in cells})
    reasons = {m: [] for m in models}
    errors = []
    grades = {}
    for path in sorted(p for p in grades_dir.rglob("*") if p.is_file()):
        parts = path.relative_to(grades_dir).parts
        if len(parts) != 3 or not parts[2].endswith(".json"):
            errors.append(f"stray file {path.relative_to(grades_dir)}")
            continue
        key = (parts[0], parts[1], parts[2][:-5])
        if key[0] not in reasons:
            errors.append(f"unknown model {key[0]}")
            continue
        if key[1] not in tasks:
            errors.append(f"unknown task {key[1]}")
            reasons[key[0]].append(f"grade for unknown task {key[1]}")
            continue
        if key not in cells:
            reasons[key[0]].append(f"unexpected grade {'/'.join(key)}")
            continue
        try:
            grade = validate_grade(json.loads(path.read_text()))
        except (OSError, ValueError, GradeError) as exc:
            reasons[key[0]].append(f"invalid grade {'/'.join(key)}: {exc}")
            continue
        cand = grade["candidate"]
        if (cand["model"], cand["task"], cand["sample_id"]) != key:
            reasons[key[0]].append(f"identity does not match path {'/'.join(key)}")
            continue
        grades[key] = grade

    hashes = sorted({g["evaluator_hash"] for g in grades.values()})
    if len(hashes) > 1:
        errors.append(f"grades come from {len(hashes)} evaluator hashes")
    if want_hash and hashes and hashes != [want_hash]:
        errors.append("evaluator hash differs from the expected one")
    hash_ok = len(hashes) <= 1 and (not want_hash or not hashes or hashes == [want_hash])

    for key in sorted(cells):
        model, task_id, _ = key
        grade = grades.get(key)
        task = tasks.get(task_id)
        if task is None:
            reasons[model].append(f"expected task {task_id} not in tasks dir")
        elif grade is None:
            reasons[model].append(f"missing grade {'/'.join(key)}")
        elif grade["status"] == "infra":
            reasons[model].append(f"infra {'/'.join(key)}: {grade.get('detail')}")
        elif grade["task_hash"] != task.hash or grade["task_version"] != task.version:
            reasons[model].append(f"task hash or version differs {'/'.join(key)}")
    if not hash_ok:
        for model in models:
            reasons[model].append("evaluator hash check failed")

    complete = [m for m in models if not reasons[m]]
    incomplete = {m: reasons[m][:20] + ([f"... {len(reasons[m]) - 20} more"] if len(reasons[m]) > 20 else [])
                  for m in models if reasons[m]}
    return {
        "ok": not errors and not incomplete,
        "evaluator_hash": hashes[0] if len(hashes) == 1 else None,
        "complete_models": complete,
        "incomplete_models": incomplete,
        "errors": sorted(set(errors)),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="fail-closed completeness check")
    ap.add_argument("--expected", required=True, type=Path)
    ap.add_argument("--grades", required=True, type=Path)
    ap.add_argument("--tasks", required=True, type=Path)
    ap.add_argument("--evaluator-hash", default=None)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)
    report = check(expected_cells(json.loads(args.expected.read_text())), args.grades,
                   load_tasks(args.tasks), args.evaluator_hash)
    text = json.dumps(report, indent=1, sort_keys=True) + "\n"
    if args.out:
        args.out.write_text(text)
    sys.stdout.write(text)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
