#!/usr/bin/env python3
"""Reference Rust solutions pass. A wrong body does not. No model download."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grade_rust import grade_text  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
out = Path("/tmp/rust-selftest")


def check(suite: str, tasks: tuple, bad_task: str, bad: str):
    os.environ["ARENA_SUITE"] = suite
    for task in tasks:
        code = (ROOT / "tasks" / suite / "reference" / f"{task}.rs").read_text()
        grade = grade_text(ROOT, "ref", task, code, "", "", out / suite / task)
        if not grade["passed"]:
            blob = ""
            log = out / suite / task / "test-out.txt"
            if log.exists():
                blob = log.read_text(errors="replace")
            raise SystemExit(f"{suite}/{task} reference failed: {grade['error']}\n{blob[-2000:]}")
        print(suite, task, grade["tests_passed"], "/", grade["tests_run"])
    grade = grade_text(ROOT, "bad", bad_task, bad, "", "", out / suite / "bad")
    if grade["passed"]:
        raise SystemExit(f"{suite} bad solution was accepted")
    print(suite, "bad rejected", grade["tests_passed"], "/", grade["tests_run"])


def main():
    check(
        "rust",
        ("fnv1a64_hex", "accept_if_current", "quote_brackets", "retry_delay_ms"),
        "fnv1a64_hex",
        "pub fn fnv1a64_hex(_data: &[u8]) -> String { String::new() }\n",
    )
    check(
        "rung2",
        ("grid_walk", "apply_ledger", "clip_spans"),
        "grid_walk",
        "pub fn grid_walk(_: u32, _: u32, _: &[(u32, u32)], _: u32, _: u32, _: &str) -> Option<(u32, u32)> { None }\n",
    )
    print("rust refs ok")


if __name__ == "__main__":
    main()
