#!/usr/bin/env python3
"""Campaign score for an ordered suite.

Every level still runs. Unlocking a later level is a score, not a skip.
Depth is the streak from level 1. Peak is the hardest level that passed,
even if an earlier one failed. The board rank stays tasks, then tests.
"""
import json
from pathlib import Path

KNOWN_ERRORS = {"no-code", "compile", "timeout"}


def level_order(root: Path, suite: str):
    if suite == "python":
        path = root / "tasks" / "catalog.json"
    else:
        path = root / "tasks" / suite / "catalog.json"
    if not path.is_file():
        return None
    tasks = json.loads(path.read_text())
    if not tasks or any("level" not in task for task in tasks):
        return None
    ordered = sorted(tasks, key=lambda task: task["level"])
    levels = [task["level"] for task in ordered]
    if len(levels) != len(set(levels)):
        raise ValueError(f"{suite} catalog repeats a level")
    return [task["id"] for task in ordered]


def classify(grade):
    if not grade:
        return "missing"
    if grade.get("passed"):
        return "pass"
    error = grade.get("error")
    if error in KNOWN_ERRORS:
        return error
    if error:
        return str(error)
    return "partial"


def model_campaign(order, tasks):
    levels = []
    depth = 0
    peak = 0
    hole = False
    first_break = None
    for index, name in enumerate(order, start=1):
        grade = tasks.get(name)
        status = classify(grade)
        tests_passed = grade.get("tests_passed", 0) if grade else 0
        tests_run = grade.get("tests_run", 0) if grade else 0
        elapsed = grade.get("elapsed_sec") if grade else None
        levels.append({
            "level": index,
            "task": name,
            "status": status,
            "tests_passed": tests_passed,
            "tests_run": tests_run,
            "elapsed_sec": elapsed,
        })
        if status == "pass":
            peak = index
            if not hole:
                depth = index
            continue
        hole = True
        if first_break is None:
            first_break = {
                "level": index,
                "task": name,
                "status": status,
                "tests_passed": tests_passed,
                "tests_run": tests_run,
            }
    return {
        "depth": depth,
        "peak": peak,
        "levels_total": len(order),
        "first_break": first_break,
        "levels": levels,
    }


def annotate(rows, order):
    if not order:
        return rows
    for row in rows:
        row["campaign"] = model_campaign(order, row["tasks"])
    return rows
