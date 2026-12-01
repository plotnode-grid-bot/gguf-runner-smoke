#!/usr/bin/env python3
"""Reference Rust solutions pass. A wrong body does not. No model download."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grade_rust import grade_text  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main():
    out = Path("/tmp/rust-selftest")
    for task in ("fnv1a64_hex", "accept_if_current", "quote_brackets", "retry_delay_ms"):
        code = (ROOT / "tasks" / "rust" / "reference" / f"{task}.rs").read_text()
        grade = grade_text(ROOT, "ref", task, code, "", "", out / task)
        if not grade["passed"]:
            blob = (out / task / "test-out.txt").read_text(errors="replace") if (out / task / "test-out.txt").exists() else ""
            raise SystemExit(f"{task} reference failed: {grade['error']}\n{blob[-2000:]}")
        print(task, grade["tests_passed"], "/", grade["tests_run"])
    bad = "pub fn fnv1a64_hex(_data: &[u8]) -> String { String::new() }\n"
    grade = grade_text(ROOT, "bad", "fnv1a64_hex", bad, "", "", out / "bad")
    if grade["passed"]:
        raise SystemExit("bad solution was accepted")
    print("bad rejected", grade["tests_passed"], "/", grade["tests_run"])
    print("rust refs ok")


if __name__ == "__main__":
    main()
