#!/usr/bin/env python3
"""Harness rules. No model download. Cargo compiles the signature stub only."""
import json
import re
import shutil
import tempfile
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness import (  # noqa: E402
    ROOT,
    WITHHELD,
    apply_scaffold,
    build_repair_prompt,
    gate,
    grade,
    model_code,
    sanitize_diagnostics,
    show_signature,
    signature_check,
    signature_for,
    user_prompt,
)
from rank import suite_sha, task_cell  # noqa: E402

FN = re.compile(r"\bfn\b")


def main():
    for name in ("system-harness-v1.txt", "system-harness-v2.txt"):
        text = (ROOT / "prompts" / name).read_text()
        if FN.search(text):
            raise SystemExit(f"{name} contains a fn token")
    for protocol in ("harness-v1", "harness-v2"):
        for task in ("grid_walk", "apply_ledger", "clip_spans"):
            text = user_prompt(protocol, task)
            if FN.search(text):
                raise SystemExit(f"{protocol} {task} prompt contains a fn token")
            if "assert_eq" in text or "plus_sign" in text:
                raise SystemExit(f"{protocol} {task} prompt leaks a test")
    if "text: &str" not in show_signature(signature_for("apply_ledger")):
        raise SystemExit("signature display lost the types")
    if FN.search(show_signature(signature_for("grid_walk"))):
        raise SystemExit("displayed signature still has fn")

    v1 = suite_sha(ROOT, "harness-v1")
    v2 = suite_sha(ROOT, "harness-v2")
    rung = suite_sha(ROOT, "rung2")
    if len({v1, v2, rung}) != 3:
        raise SystemExit(f"suite hashes collided {v1} {v2} {rung}")
    print("hashes", v1, v2, rung)

    if task_cell({"passed": True}) != "pass":
        raise SystemExit("plain pass cell changed")
    arrow = task_cell({
        "passed": True,
        "repaired": True,
        "attempt0_passed": False,
        "attempt0_error": "compile",
        "attempt0_tests_passed": 0,
        "attempt0_tests_run": 0,
    })
    if arrow != "compile → pass":
        raise SystemExit(f"repair cell is {arrow}")

    ref = (ROOT / "tasks" / "rung2" / "reference" / "apply_ledger.rs").read_text()
    wrapped = apply_scaffold(
        "fn helper(x: u64) -> u64 { x }\n\nfn apply_ledger(start: u64, text: String) -> Option<u64> {\n    let _ = helper(start);\n    None\n}\n",
        "apply_ledger",
        signature_for("apply_ledger"),
    )
    if wrapped.count("fn apply_ledger") != 1:
        raise SystemExit(f"scaffold duplicated the entry\n{wrapped}")
    if "pub fn apply_ledger(start: u64, text: &str)" not in wrapped:
        raise SystemExit(f"scaffold missed the header\n{wrapped}")
    if "fn helper" not in wrapped or "helper(start)" not in wrapped:
        raise SystemExit(f"scaffold dropped the helper\n{wrapped}")
    if "String" in wrapped.split("fn helper", 1)[0]:
        raise SystemExit("old signature leaked into the prefix")
    body_only = apply_scaffold("let _ = (start, text);\nNone\n", "apply_ledger", signature_for("apply_ledger"))
    if not body_only.startswith("pub fn apply_ledger"):
        raise SystemExit(body_only)
    braced = 'pub fn apply_ledger(start: u64, text: &str) -> Option<u64> {\n    let s = "{";\n    let _ = (s, start, text);\n    Some(start)\n}\n'
    again = apply_scaffold(braced, "apply_ledger", signature_for("apply_ledger"))
    if 'let s = "{";' not in again or again.count("{") < 2:
        raise SystemExit(f"brace scanner cut a string\n{again}")

    hidden = (ROOT / "tasks" / "rung2" / "tests" / "apply_ledger.rs").read_text()
    leaked = sanitize_diagnostics(
        "error[E0308]: mismatched types\n --> tasks/rung2/tests/check.rs:4:5\n" + hidden
    )
    if leaked != WITHHELD or "example_one_add" in leaked or "assert_eq" in leaked:
        raise SystemExit("hidden tests were not withheld")
    kept = sanitize_diagnostics(
        "Compiling sol v0.1.0\n"
        "error[E0603]: function `apply_ledger` is private\n"
        " --> /tmp/crate/tests/signature.rs:4:20\n"
        "  |\n"
        "4 |     let _got: Option<u64> = apply_ledger(0, \"\");\n"
    )
    if "E0603" not in kept or "/tmp/" in kept or "assert_eq" in kept:
        raise SystemExit(f"diagnostic sanitizer failed\n{kept}")

    prompt = build_repair_prompt("harness-v1", "apply_ledger", "let x = 1;", kept)
    if FN.search(prompt) or "assert_eq" in prompt or "example_one_add" in prompt or "E0603" not in prompt:
        raise SystemExit("v1 repair prompt is unsafe\n" + prompt)
    prompt2 = build_repair_prompt("harness-v2", "clip_spans", "let x = 1;", "error[E0308]: mismatched types")
    if FN.search(prompt2) or "spans: &[(u32, u32)]" not in prompt2:
        raise SystemExit("v2 repair prompt lost the header or gained fn\n" + prompt2)

    ok, raw = signature_check(ref, "apply_ledger")
    if not ok:
        raise SystemExit("reference failed the signature stub\n" + raw[-2000:])
    private = ref.replace("pub fn apply_ledger", "fn apply_ledger", 1)
    ok, raw = signature_check(private, "apply_ledger")
    if ok or "E0603" not in raw:
        raise SystemExit("private entry was accepted\n" + raw[-2000:])
    clean = sanitize_diagnostics(raw)
    if "example_one_add" in clean or "assert_eq" in clean or "check.rs" in clean or "E0603" not in clean:
        raise SystemExit("private diagnostic leaked or dropped E0603\n" + clean)
    string_sig = ref.replace(
        "pub fn apply_ledger(start: u64, text: &str) -> Option<u64>",
        "pub fn apply_ledger(start: u64, text: String) -> Option<u64>",
        1,
    )
    ok, raw = signature_check(string_sig, "apply_ledger")
    if ok or "E0308" not in raw:
        raise SystemExit("String parameter was accepted\n" + raw[-2000:])
    for task in ("grid_walk", "clip_spans"):
        code = (ROOT / "tasks" / "rung2" / "reference" / f"{task}.rs").read_text()
        ok, raw = signature_check(code, task)
        if not ok:
            raise SystemExit(f"{task} reference failed the stub\n" + raw[-2000:])
        print(task, "stub ok")

    scratch = Path(tempfile.mkdtemp(prefix="harness-grade-"))
    try:
        task_dir = scratch / "apply_ledger"
        attempt = task_dir / "attempt0"
        attempt.mkdir(parents=True)
        (attempt / "completion.txt").write_text("```rust\n" + ref + "```\n")
        (attempt / "time.txt").write_text("")
        gate("harness-v1", "apply_ledger", task_dir)
        if (task_dir / "needs_repair").read_text().strip() != "0":
            raise SystemExit("reference was sent to repair\n" + (task_dir / "check.txt").read_text())
        if (task_dir / "repair-prompt.txt").exists():
            raise SystemExit("repair prompt written for a clean compile")
        grade("harness-v1", "ref", "apply_ledger", task_dir, "attempt0")
        result = json.loads((task_dir / "grade.json").read_text())
        if not result["passed"] or result["repaired"] or result["protocol"] != "harness-v1":
            raise SystemExit(f"reference grade failed {result}")
        print("reference graded", result["tests_passed"], "/", result["tests_run"])

        bad = task_dir / "bad"
        bad_attempt = bad / "attempt0"
        bad_attempt.mkdir(parents=True)
        (bad_attempt / "completion.txt").write_text("```rust\n" + private + "```\n")
        gate("harness-v1", "apply_ledger", bad)
        repair = (bad / "repair-prompt.txt").read_text()
        if "example_one_add" in repair or "assert_eq" in repair or "check.rs" in repair:
            raise SystemExit("repair prompt contains a hidden test\n" + repair)
        if "E0603" not in repair:
            raise SystemExit("repair prompt missed E0603\n" + repair)
        print("private repair withheld tests")
    finally:
        shutil.rmtree(scratch, ignore_errors=True)

    coded = model_code("```rust\nlet _ = (start, text);\nNone\n```\n", "apply_ledger", "harness-v2")
    if "pub fn apply_ledger(start: u64, text: &str)" not in coded:
        raise SystemExit(f"v2 did not install the header\n{coded}")
    print("harness ok")


if __name__ == "__main__":
    main()
