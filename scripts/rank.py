#!/usr/bin/env python3
"""Build a test-only leaderboard. Speed is reported and does not break ties."""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path


def find_grades(collected: Path):
    return list(collected.rglob("grade.json"))


def suite_sha(root: Path) -> str:
    h = hashlib.sha256()
    paths = [root / "tasks" / "catalog.json"]
    paths += sorted((root / "tasks" / "tests").glob("*.py"))
    for path in paths:
        h.update(path.name.encode())
        h.update(b"\0")
        h.update(path.read_bytes())
        h.update(b"\0")
    return h.hexdigest()[:12]


def load_rows(collected: Path):
    by_model = {}
    for path in find_grades(collected):
        grade = json.loads(path.read_text())
        row = by_model.setdefault(grade["id"], {
            "id": grade["id"],
            "tasks": {},
        })
        row["tasks"][grade["task"]] = grade
    rows = []
    for row in by_model.values():
        grades = list(row["tasks"].values())
        elapsed = [g["elapsed_sec"] for g in grades if g.get("elapsed_sec") is not None]
        rss = [g["rss_kib"] for g in grades if g.get("rss_kib")]
        rows.append({
            "id": row["id"],
            "tasks_passed": sum(1 for g in grades if g.get("passed")),
            "tasks_total": len(grades),
            "tests_passed": sum(g.get("tests_passed", 0) for g in grades),
            "tests_run": sum(g.get("tests_run", 0) for g in grades),
            "gen_sec": round(sum(elapsed), 2) if elapsed else None,
            "rss_gib": round(max(rss) / 1024 / 1024, 2) if rss else None,
            "tasks": {
                name: {
                    "passed": g.get("passed"),
                    "tests_passed": g.get("tests_passed"),
                    "tests_run": g.get("tests_run"),
                    "error": g.get("error"),
                }
                for name, g in sorted(row["tasks"].items())
            },
        })
    rows.sort(key=lambda r: (-r["tasks_passed"], -r["tests_passed"], r["id"]))
    return rows


def quality_tie(a, b):
    return a["tasks_passed"] == b["tasks_passed"] and a["tests_passed"] == b["tests_passed"]


def markdown(rows, meta):
    if not rows:
        return "# Arena leaderboard\n\nNo grade files were found.\n"
    top = rows[0]
    tied = [r["id"] for r in rows if quality_tie(r, top)]
    if len(tied) == 1:
        headline = f"**{top['id']}** is the winner on this suite ({top['tasks_passed']}/{top['tasks_total']} tasks, {top['tests_passed']}/{top['tests_run']} tests)."
    else:
        headline = (
            f"Tie on this suite between **{', '.join(tied)}** "
            f"({top['tasks_passed']}/{top['tasks_total']} tasks, {top['tests_passed']}/{top['tests_run']} tests). "
            "Generation time does not break a quality tie."
        )
    lines = [
        "# Arena leaderboard",
        "",
        headline,
        "",
        "Quality is hidden unit tests only. A model vote is not used here.",
        "",
        f"- run: `{meta.get('run_id') or 'local'}`",
        f"- wave: `{meta.get('wave') or 'n/a'}`",
        f"- sha: `{meta.get('sha') or 'n/a'}`",
        f"- suite: `{meta.get('suite')}`",
        "",
        "| rank | model | tasks | tests | gen sec | peak RSS |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    rank = 0
    last = None
    for i, row in enumerate(rows):
        if last is None or not quality_tie(row, last):
            rank = i + 1
            last = row
        gen = "n/a" if row["gen_sec"] is None else f"{row['gen_sec']:.1f}"
        rss = "n/a" if row["rss_gib"] is None else f"{row['rss_gib']:.2f} GiB"
        lines.append(
            f"| {rank} | {row['id']} | {row['tasks_passed']}/{row['tasks_total']} | "
            f"{row['tests_passed']}/{row['tests_run']} | {gen} | {rss} |"
        )
    lines += ["", "## Per task", ""]
    task_names = []
    for row in rows:
        for name in row["tasks"]:
            if name not in task_names:
                task_names.append(name)
    header = "| model | " + " | ".join(task_names) + " |"
    sep = "| --- | " + " | ".join("---:" for _ in task_names) + " |"
    lines += [header, sep]
    for row in rows:
        cells = []
        for name in task_names:
            g = row["tasks"].get(name)
            if not g:
                cells.append("missing")
            elif g["passed"]:
                cells.append("pass")
            elif g.get("error"):
                cells.append(g["error"])
            else:
                cells.append(f"{g['tests_passed']}/{g['tests_run']}")
        lines.append("| " + row["id"] + " | " + " | ".join(cells) + " |")
    lines.append("")
    return "\n".join(lines)


def copy_completions(collected: Path, dest: Path):
    for grade_path in find_grades(collected):
        grade = json.loads(grade_path.read_text())
        src = grade_path.parent
        model_dir = dest / grade["id"]
        model_dir.mkdir(parents=True, exist_ok=True)
        (model_dir / f"{grade['task']}.grade.json").write_text(json.dumps(grade, indent=2) + "\n")
        completion = src / "completion.txt"
        if completion.exists():
            (model_dir / f"{grade['task']}.txt").write_text(completion.read_text(errors="replace"))
        solution = src / "solution.py"
        if solution.exists():
            (model_dir / f"{grade['task']}.py").write_text(solution.read_text(errors="replace"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("collected")
    parser.add_argument("dest")
    parser.add_argument("--wave", default=os.environ.get("ARENA_WAVE", ""))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    collected = Path(args.collected)
    dest = Path(args.dest)
    if dest.exists():
        for child in dest.iterdir():
            if child.is_dir():
                for nested in child.rglob("*"):
                    if nested.is_file():
                        nested.unlink()
                for nested in sorted(child.rglob("*"), reverse=True):
                    if nested.is_dir():
                        nested.rmdir()
                child.rmdir()
            elif child.is_file() and child.name != ".gitkeep":
                child.unlink()
    dest.mkdir(parents=True, exist_ok=True)
    rows = load_rows(collected)
    meta = {
        "run_id": os.environ.get("GITHUB_RUN_ID", ""),
        "sha": os.environ.get("GITHUB_SHA", ""),
        "wave": args.wave,
        "suite": suite_sha(root),
        "repository": os.environ.get("GITHUB_REPOSITORY", ""),
    }
    board = {"meta": meta, "rows": rows}
    (dest / "leaderboard.json").write_text(json.dumps(board, indent=2) + "\n")
    text = markdown(rows, meta)
    (dest / "leaderboard.md").write_text(text)
    copy_completions(collected, dest)
    print(text)
    if not rows:
        sys.exit(1)


if __name__ == "__main__":
    main()
