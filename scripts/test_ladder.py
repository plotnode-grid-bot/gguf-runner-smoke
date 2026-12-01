#!/usr/bin/env python3
"""The campaign score is a streak, not a reason to skip later levels."""
import json
import tempfile
from pathlib import Path

from ladder import annotate, level_order, model_campaign


def grade(passed, tests_passed=1, tests_run=1, error=None, elapsed=1.0):
    return {
        "passed": passed,
        "tests_passed": tests_passed,
        "tests_run": tests_run,
        "error": error,
        "elapsed_sec": elapsed,
    }


def test_streak_and_hole():
    order = ["a", "b", "c", "d"]
    campaign = model_campaign(order, {
        "a": grade(True, elapsed=2),
        "b": grade(True, elapsed=3),
        "c": grade(False, 4, 9, error=None, elapsed=5),
        "d": grade(True, elapsed=8),
    })
    assert campaign["depth"] == 2
    assert campaign["peak"] == 4
    assert campaign["first_break"]["level"] == 3
    assert campaign["first_break"]["status"] == "partial"
    assert campaign["first_break"]["tests_passed"] == 4
    assert [level["status"] for level in campaign["levels"]] == ["pass", "pass", "partial", "pass"]


def test_early_miss_does_not_hide_a_later_pass():
    campaign = model_campaign(["a", "b"], {
        "a": grade(False, 0, 0, error="compile"),
        "b": grade(True),
    })
    assert campaign["depth"] == 0
    assert campaign["peak"] == 2
    assert campaign["first_break"]["status"] == "compile"


def test_missing_and_known_errors():
    campaign = model_campaign(["a", "b", "c"], {"b": grade(False, error="no-code")})
    assert [level["status"] for level in campaign["levels"]] == ["missing", "no-code", "missing"]
    assert campaign["depth"] == 0
    assert campaign["peak"] == 0


def test_level_field_is_required():
    with tempfile.TemporaryDirectory() as raw:
        root = Path(raw)
        catalog = root / "tasks" / "ladder"
        catalog.mkdir(parents=True)
        (catalog / "catalog.json").write_text(json.dumps([
            {"id": "hard", "level": 2},
            {"id": "easy", "level": 1},
        ]))
        assert level_order(root, "ladder") == ["easy", "hard"]
        plain = root / "tasks" / "rust"
        plain.mkdir(parents=True)
        (plain / "catalog.json").write_text(json.dumps([{"id": "grid_walk"}]))
        assert level_order(root, "rust") is None


def test_annotate_does_not_resort():
    rows = [
        {"id": "slow", "tasks": {"a": grade(True), "b": grade(True)}},
        {"id": "fast-miss", "tasks": {"a": grade(False, error="timeout"), "b": grade(True)}},
    ]
    annotate(rows, ["a", "b"])
    assert [row["id"] for row in rows] == ["slow", "fast-miss"]
    assert rows[0]["campaign"]["depth"] == 2
    assert rows[1]["campaign"]["depth"] == 0


if __name__ == "__main__":
    test_streak_and_hole()
    test_early_miss_does_not_hide_a_later_pass()
    test_missing_and_known_errors()
    test_level_field_is_required()
    test_annotate_does_not_resort()
    print("ladder ok")
