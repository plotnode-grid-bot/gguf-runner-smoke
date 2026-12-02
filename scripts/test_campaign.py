#!/usr/bin/env python3
"""Campaign policy. No model and no network."""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from campaign import chain_plan, judge, next_match  # noqa: E402
from rank import suite_sha  # noqa: E402

REPO = Path(__file__).resolve().parents[1]


def grade(model, task, passed, tests, tps=4.0):
    return {
        "id": model,
        "task": task,
        "passed": passed,
        "tests_passed": tests if passed else 0,
        "tests_run": tests,
        "tests_failed": 0 if passed else tests,
        "tests_errors": 0,
        "elapsed_sec": 10.0,
        "user_sec": 20.0,
        "gen_tps": tps,
        "prompt_tps": 30.0,
        "rss_kib": 1000000,
        "error": None if passed else "fail",
    }


def write_published(latest, model, task, passed, tests, tps=4.0):
    dest = latest / model
    dest.mkdir(parents=True, exist_ok=True)
    payload = grade(model, task, passed, tests, tps)
    (dest / f"{task}.grade.json").write_text(json.dumps(payload, indent=2) + "\n")
    (dest / f"{task}.completion.txt").write_text("ok\n")


def write_collected(root, model, task, passed, tests, tps=4.0):
    dest = root / model / task
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "grade.json").write_text(json.dumps(grade(model, task, passed, tests, tps), indent=2) + "\n")
    (dest / "completion.txt").write_text("ok\n")
    return root


def build(tmp: Path):
    # A one-task suite, so "complete" means the one task `only` was graded.
    shutil.copytree(REPO / "tasks" / "rust", tmp / "tasks" / "rust")
    (tmp / "tasks" / "rust" / "catalog.json").write_text(json.dumps([{"id": "only", "entry": "only"}]))
    digest = suite_sha(tmp, "rust")
    latest = tmp / "results" / "rust" / "latest"
    latest.mkdir(parents=True)
    write_published(latest, "strong", "only", True, 5, 8)
    write_published(latest, "weak", "only", False, 5, 3)
    board = {
        "meta": {"suite": digest, "suite_name": "rust", "run_id": "base", "wave": "all"},
        "rows": [
            {"id": "strong", "tasks_passed": 1, "tasks_total": 1, "tests_passed": 5, "tests_run": 5, "gen_tps": 8},
            {"id": "weak", "tasks_passed": 0, "tasks_total": 1, "tests_passed": 0, "tests_run": 5, "gen_tps": 3},
        ],
    }
    (latest / "leaderboard.json").write_text(json.dumps(board, indent=2) + "\n")
    (tmp / "models.json").write_text(json.dumps([
        {"id": "strong", "wave": "rest", "family": "s", "license": "MIT", "repo": "o/s", "file": "s.gguf"},
        {"id": "weak", "wave": "rest", "family": "w", "license": "MIT", "repo": "o/w", "file": "w.gguf"},
    ], indent=2) + "\n")
    (tmp / "pool.json").write_text(json.dumps([
        {"id": "challenger", "wave": "rest", "family": "c", "license": "MIT", "repo": "o/c", "file": "c.gguf"},
        {"id": "second", "wave": "rest", "family": "z", "license": "MIT", "repo": "o/z", "file": "z.gguf"},
    ], indent=2) + "\n")
    return digest


def main():
    with tempfile.TemporaryDirectory() as raw:
        root = Path(raw)
        digest = build(root)
        nxt = next_match(root, "rust")
        assert nxt["done"] is False
        assert nxt["challenger"] == "challenger"
        assert nxt["replace"] == "weak"
        assert nxt["suite"] == digest

        os.environ["GITHUB_RUN_ID"] = "run-reject"
        collected = write_collected(root / "collected-bad", "challenger", "only", False, 5, 3.0)
        rejected = judge(root, "rust", "weak", "challenger", collected)
        assert rejected["accept"] is False
        assert json.loads((root / "models.json").read_text())[1]["id"] == "weak"
        # A judged challenger is not picked again. The loser stays on the roster.
        nxt = next_match(root, "rust")
        assert nxt["challenger"] == "second"
        assert nxt["replace"] == "weak"

        os.environ["GITHUB_RUN_ID"] = "run-accept"
        collected = write_collected(root / "collected-good", "second", "only", True, 5, 9)
        accepted = judge(root, "rust", "weak", "second", collected)
        assert accepted["accept"] is True, accepted
        models = json.loads((root / "models.json").read_text())
        assert [m["id"] for m in models] == ["strong", "second"]
        pool = json.loads((root / "pool.json").read_text())
        assert [m["id"] for m in pool] == ["challenger", "weak"]
        board = json.loads((root / "results" / "rust" / "latest" / "leaderboard.json").read_text())
        ids = [row["id"] for row in board["rows"]]
        assert ids == ["second", "strong"], ids
        assert board["meta"]["replaced"] == "weak"
        assert board["meta"]["spliced_from"] == "base"
        assert "second" in (root / "results" / "rust" / "latest" / "leaderboard.md").read_text()
        # Demoted weak and the rejected challenger are both skipped.
        assert next_match(root, "rust")["done"] is True

        assert chain_plan(root, "rust", "true", "1")["dispatch"] is False
        # Nothing left, so a remaining budget still does not dispatch.
        assert chain_plan(root, "rust", "true", "3")["dispatch"] is False

    with tempfile.TemporaryDirectory() as raw:
        root = Path(raw)
        build(root)
        plan = chain_plan(root, "rust", "true", "3")
        assert plan["dispatch"] is True
        assert plan["challenger"] == "challenger"
        assert plan["budget"] == "2"
        assert chain_plan(root, "rust", "false", "3")["dispatch"] is False
        assert chain_plan(root, "rust", "true", "50")["budget"] == "39"
    print("campaign ok")


if __name__ == "__main__":
    main()
