#!/usr/bin/env python3
"""Build a test-only leaderboard. Speed is reported and does not break ties."""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

from ladder import annotate, level_order


def find_grades(collected: Path):
    return list(collected.rglob("grade.json"))


def suite_sha(root: Path, suite: str) -> str:
    h = hashlib.sha256()
    if suite == "python":
        paths = [root / "tasks" / "catalog.json"]
        paths += sorted((root / "tasks" / "tests").glob("*.py"))
    elif suite in {"rust", "rung2"}:
        base = root / "tasks" / suite
        paths = [base / "catalog.json"]
        paths += sorted((base / "tests").glob("*.rs"))
        paths += sorted((base / "prompts").glob("*.txt"))
    elif suite in {"harness-v1", "harness-v2"}:
        base = root / "tasks" / "rung2"
        harness = root / "tasks" / "harness"
        paths = [base / "catalog.json"]
        paths += sorted((base / "tests").glob("*.rs"))
        paths += sorted((base / "prompts").glob("*.txt"))
        paths += sorted((harness / "stubs").glob("*.rs"))
        paths.append(harness / f"{suite}.txt")
        paths.append(root / "prompts" / f"system-{suite}.txt")
        paths.append(root / "prompts" / "harness-repair.txt")
        paths.append(root / "prompts" / f"harness-mode-{suite.removeprefix('harness-')}.txt")
        if suite == "harness-v2":
            paths.append(harness / "signatures.json")
            paths.append(root / "prompts" / "harness-v2-tail.txt")
    else:
        raise ValueError(f"unknown suite {suite}")
    for path in paths:
        h.update(path.name.encode())
        h.update(b"\0")
        h.update(path.read_bytes())
        h.update(b"\0")
    return h.hexdigest()[:12]


def catalog_ids(root: Path, suite: str):
    """Task ids the suite is supposed to contain, or None when unknown."""
    if suite == "python":
        path = root / "tasks" / "catalog.json"
    elif suite in {"rust", "rung2"}:
        path = root / "tasks" / suite / "catalog.json"
    elif suite in {"harness-v1", "harness-v2"}:
        path = root / "tasks" / "rung2" / "catalog.json"
    else:
        return None
    if not path.is_file():
        return None
    return [task["id"] for task in json.loads(path.read_text())]


def _nums(grades, key):
    return [g[key] for g in grades if isinstance(g.get(key), (int, float))]


def _mean(values):
    if not values:
        return None
    return round(sum(values) / len(values), 2)


def _weighted(grades, token_key, ms_key):
    pairs = []
    for grade in grades:
        tokens = grade.get(token_key)
        ms = grade.get(ms_key)
        if not isinstance(tokens, (int, float)) or not isinstance(ms, (int, float)):
            return None
        pairs.append((tokens, ms))
    if not pairs:
        return None
    ms = sum(pair[1] for pair in pairs)
    if ms <= 0:
        return None
    tokens = sum(pair[0] for pair in pairs)
    return round(tokens / (ms / 1000.0), 2)


def _fmt(value, digits=1, suffix=""):
    if not isinstance(value, (int, float)):
        return "n/a"
    return f"{value:.{digits}f}{suffix}"


def load_rows(collected: Path, expected=None):
    """One row per model. `expected` is the suite's task ids, when known.

    A row is incomplete when a task is missing or any cell is an infra failure.
    Incomplete rows are not ranked. Tasks where tests did not run because of
    infra are not counted as failures of the model.
    """
    by_model = {}
    for path in find_grades(collected):
        grade = json.loads(path.read_text())
        row = by_model.setdefault(grade["id"], {"id": grade["id"], "tasks": {}})
        row["tasks"][grade["task"]] = grade
    rows = []
    for row in by_model.values():
        grades = list(row["tasks"].values())
        elapsed = _nums(grades, "elapsed_sec")
        user = _nums(grades, "user_sec")
        rss = _nums(grades, "rss_kib")
        gen_mean = _mean(_nums(grades, "gen_tps"))
        prompt_mean = _mean(_nums(grades, "prompt_tps"))
        gen_weighted = _weighted(grades, "eval_tokens", "eval_ms")
        prompt_weighted = _weighted(grades, "prompt_tokens", "prompt_ms")
        prompt_tokens = _nums(grades, "prompt_tokens")
        eval_tokens = _nums(grades, "eval_tokens")
        infra = sorted(name for name, g in row["tasks"].items() if g.get("error") == "infra")
        missing = sorted(name for name in (expected or []) if name not in row["tasks"])
        rows.append({
            "id": row["id"],
            "incomplete": bool(infra or missing),
            "infra_tasks": infra,
            "missing_tasks": missing,
            "tasks_passed": sum(1 for g in grades if g.get("passed")),
            "tasks_total": len(expected) if expected else len(grades),
            "tests_passed": sum(g.get("tests_passed", 0) for g in grades),
            "tests_run": sum(g.get("tests_run", 0) for g in grades),
            "gen_sec": round(sum(elapsed), 2) if elapsed else None,
            "user_sec": round(sum(user), 2) if user else None,
            "gen_tps": gen_weighted if gen_weighted is not None else gen_mean,
            "gen_tps_mean": gen_mean,
            "prompt_tps": prompt_weighted if prompt_weighted is not None else prompt_mean,
            "prompt_tokens": None if len(prompt_tokens) != len(grades) else int(sum(prompt_tokens)),
            "eval_tokens": None if len(eval_tokens) != len(grades) else int(sum(eval_tokens)),
            "rss_gib": round(max(rss) / 1024 / 1024, 2) if rss else None,
            "tasks": {
                name: {
                    "passed": g.get("passed"),
                    "tests_passed": g.get("tests_passed"),
                    "tests_run": g.get("tests_run"),
                    "error": g.get("error"),
                    "infra_reason": g.get("infra_reason"),
                    "hit_cap": g.get("hit_cap"),
                    "exit_status": g.get("exit_status"),
                    "elapsed_sec": g.get("elapsed_sec"),
                    "gen_tps": g.get("gen_tps"),
                    "prompt_tps": g.get("prompt_tps"),
                    "prompt_tokens": g.get("prompt_tokens"),
                    "eval_tokens": g.get("eval_tokens"),
                    "rss_kib": g.get("rss_kib"),
                    "repaired": g.get("repaired"),
                    "attempt0_passed": g.get("attempt0_passed"),
                    "attempt0_error": g.get("attempt0_error"),
                    "attempt0_tests_passed": g.get("attempt0_tests_passed"),
                    "attempt0_tests_run": g.get("attempt0_tests_run"),
                    "attempt0_rustc": g.get("attempt0_rustc"),
                }
                for name, g in sorted(row["tasks"].items())
            },
        })
    rows.sort(key=lambda r: (-r["tasks_passed"], -r["tests_passed"], r["id"]))
    return rows


def split_rows(rows):
    """(ranked, incomplete). Only complete rows are ranked."""
    ranked = [r for r in rows if not r.get("incomplete")]
    incomplete = [r for r in rows if r.get("incomplete")]
    return ranked, incomplete


def quality_tie(a, b):
    return a["tasks_passed"] == b["tasks_passed"] and a["tests_passed"] == b["tests_passed"]


def task_cell(grade):
    if not grade:
        return "missing"

    def status(passed, error, tests_passed, tests_run):
        if passed:
            return "pass"
        if error:
            return str(error)
        return f"{tests_passed}/{tests_run}"

    after = status(
        grade.get("passed"),
        grade.get("error"),
        grade.get("tests_passed"),
        grade.get("tests_run"),
    )
    if grade.get("repaired") and grade.get("attempt0_passed") is not None:
        before = status(
            grade.get("attempt0_passed"),
            grade.get("attempt0_error"),
            grade.get("attempt0_tests_passed"),
            grade.get("attempt0_tests_run"),
        )
        return f"{before} → {after}"
    return after


def incomplete_section(incomplete):
    if not incomplete:
        return []
    lines = [
        "",
        "## Incomplete, not ranked",
        "",
        "These models have a missing task or a cell that died from infrastructure, not from the model. They are not ranked and not compared. Run them again.",
        "",
        "| model | infra cells | missing tasks | tasks passed so far |",
        "| --- | --- | --- | ---: |",
    ]
    for row in incomplete:
        lines.append(
            f"| {row['id']} | {', '.join(row.get('infra_tasks') or []) or 'none'} | "
            f"{', '.join(row.get('missing_tasks') or []) or 'none'} | "
            f"{row['tasks_passed']}/{row['tasks_total']} |"
        )
    return lines


def markdown(rows, meta, incomplete=()):
    incomplete = list(incomplete)
    if not rows and not incomplete:
        return "# Arena leaderboard\n\nNo grade files were found.\n"
    if not rows:
        return "\n".join(["# Arena leaderboard", "", "No model finished every task, so nothing is ranked."] + incomplete_section(incomplete) + [""])
    top = rows[0]
    tied = [r["id"] for r in rows if quality_tie(r, top)]
    if len(tied) == 1:
        headline = (
            f"**{top['id']}** is the winner on this suite "
            f"({top['tasks_passed']}/{top['tasks_total']} tasks, "
            f"{top['tests_passed']}/{top['tests_run']} tests)."
        )
    else:
        headline = (
            f"Tie on this suite between **{', '.join(tied)}** "
            f"({top['tasks_passed']}/{top['tasks_total']} tasks, "
            f"{top['tests_passed']}/{top['tests_run']} tests). "
            "Generation time does not break a quality tie."
        )
    lines = [
        "# Arena leaderboard",
        "",
        headline,
        "",
        "Quality is hidden unit tests only. A model vote is not used here.",
        "",
    ]
    if str(meta.get("suite_name", "")).startswith("harness"):
        lines += [
            "This is a harness protocol. It is not the rust, rung2, or split board. Do not merge those ranks.",
            "A cell written as `before → after` was compiled once, then repaired once. The rank uses the second reply.",
            "",
        ]
    lines += [
        f"- run: `{meta.get('run_id') or 'local'}`",
        f"- wave: `{meta.get('wave') or 'n/a'}`",
        f"- suite name: `{meta.get('suite_name')}`",
        f"- sha: `{meta.get('sha') or 'n/a'}`",
        f"- suite: `{meta.get('suite')}`",
        "",
        "| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    rank = 0
    last = None
    for i, row in enumerate(rows):
        if last is None or not quality_tie(row, last):
            rank = i + 1
            last = row
        lines.append(
            f"| {rank} | {row['id']} | {row['tasks_passed']}/{row['tasks_total']} | "
            f"{row['tests_passed']}/{row['tests_run']} | {_fmt(row['gen_sec'])} | "
            f"{_fmt(row['gen_tps'])} | {_fmt(row['prompt_tps'])} | "
            f"{_fmt(row['rss_gib'], 2, ' GiB')} |"
        )
    lines += [
        "",
        "Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.",
        "",
        "| model | prompt tok | gen tok | user sec |",
        "| --- | ---: | ---: | ---: |",
    ]
    for row in rows:
        lines.append(
            f"| {row['id']} | {_fmt(row['prompt_tokens'], 0)} | {_fmt(row['eval_tokens'], 0)} | {_fmt(row['user_sec'])} |"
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
            cells.append(task_cell(g))
        lines.append("| " + row["id"] + " | " + " | ".join(cells) + " |")
    if any(row.get("campaign") for row in rows):
        lines += [
            "",
            "## Campaign",
            "",
            "Depth is the streak from level 1. Peak is the hardest level cleared, even with a hole below it. Every level still runs. Depth does not change the rank.",
            "",
            "| model | depth | peak | first break |",
            "| --- | ---: | ---: | --- |",
        ]
        for row in rows:
            campaign = row["campaign"]
            broken = campaign["first_break"]
            if broken is None:
                where = "cleared"
            else:
                where = (
                    f"L{broken['level']} {broken['task']} {broken['status']} "
                    f"{broken['tests_passed']}/{broken['tests_run']}"
                )
            lines.append(
                f"| {row['id']} | {campaign['depth']}/{campaign['levels_total']} | "
                f"{campaign['peak']} | {where} |"
            )
    lines += incomplete_section(incomplete)
    lines.append("")
    return "\n".join(lines)


def write_jsonl(rows, dest: Path):
    lines = []
    for row in rows:
        for name, task in row["tasks"].items():
            flat = {"id": row["id"], "task": name}
            flat.update(task)
            lines.append(json.dumps(flat, sort_keys=True))
    (dest / "metrics.jsonl").write_text(("\n".join(lines) + "\n") if lines else "")


def copy_completions(collected: Path, dest: Path):
    seen = set()
    for grade_path in find_grades(collected):
        grade = json.loads(grade_path.read_text())
        src = grade_path.parent
        model_dir = dest / grade["id"]
        model_dir.mkdir(parents=True, exist_ok=True)
        (model_dir / f"{grade['task']}.grade.json").write_text(json.dumps(grade, indent=2) + "\n")
        for name in ("completion.txt", "solution.py", "solution.rs", "time.txt", "stderr.txt", "test-out.txt", "llama.log", "attempt0.completion.txt", "attempt0.solution.rs", "attempt0.test-out.txt", "check.txt", "repair-prompt.txt"):
            file = src / name
            if file.exists():
                (model_dir / f"{grade['task']}.{name}").write_text(file.read_text(errors="replace"))
        if grade["id"] in seen:
            continue
        seen.add(grade["id"])
        model_root = src.parent
        for name in ("machine.json", "protocol.json"):
            file = model_root / name
            if file.exists():
                (model_dir / name).write_text(file.read_text(errors="replace"))


def clear_dest(dest: Path):
    if not dest.exists():
        return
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("collected")
    parser.add_argument("dest")
    parser.add_argument("--wave", default=os.environ.get("ARENA_WAVE", ""))
    parser.add_argument("--suite", default=os.environ.get("ARENA_SUITE", "python"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    collected = Path(args.collected)
    dest = Path(args.dest)
    clear_dest(dest)
    dest.mkdir(parents=True, exist_ok=True)
    all_rows = load_rows(collected, catalog_ids(root, args.suite))
    annotate(all_rows, level_order(root, args.suite))
    rows, incomplete = split_rows(all_rows)
    meta = {
        "run_id": os.environ.get("GITHUB_RUN_ID", ""),
        "sha": os.environ.get("GITHUB_SHA", ""),
        "wave": args.wave,
        "suite_name": args.suite,
        "suite": suite_sha(root, args.suite),
        "repository": os.environ.get("GITHUB_REPOSITORY", ""),
    }
    board = {"meta": meta, "rows": rows, "incomplete": incomplete}
    (dest / "leaderboard.json").write_text(json.dumps(board, indent=2) + "\n")
    text = markdown(rows, meta, incomplete)
    (dest / "leaderboard.md").write_text(text)
    write_jsonl(all_rows, dest)
    copy_completions(collected, dest)
    print(text)
    if not all_rows:
        sys.exit(1)


if __name__ == "__main__":
    main()
