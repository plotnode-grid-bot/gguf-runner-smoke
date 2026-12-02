#!/usr/bin/env python3
"""Grade one Rust completion with cargo test. Compile failures are data."""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_solution import isolate_reply  # noqa: E402
from metrics import infra_failure, measure  # noqa: E402


CARGO_TEST_CMD = ["cargo", "test", "--test", "check", "--", "--test-threads=1"]


def run_group(cmd, cwd, env, timeout):
    """Run cmd in its own process group. On timeout kill the whole group.

    Raises subprocess.TimeoutExpired after the group is dead. Returns
    (returncode, stdout, stderr).
    """
    proc = subprocess.Popen(
        cmd,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        errors="replace",
        start_new_session=True,
    )
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        proc.communicate()
        raise
    return proc.returncode, out, err


def extract_rust(text: str, entry: str) -> str:
    body = isolate_reply(text)
    fences = re.findall(r"```(?:rust|rs)?[^\n]*\n(.*?)```", body, flags=re.I | re.S)
    if fences:
        for block in reversed(fences):
            if re.search(rf"\bfn\s+{re.escape(entry)}\b", block):
                return block.strip() + "\n"
        return fences[-1].strip() + "\n"
    if not re.search(rf"\bfn\s+{re.escape(entry)}\b", body):
        return ""
    lines = body.splitlines()
    start = 0
    for i, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped.startswith(("pub ", "fn ", "use ", "//", "#[", "#!")) or re.search(
            rf"\bfn\s+{re.escape(entry)}\b", stripped
        ):
            start = i
            break
    return "\n".join(lines[start:]).strip() + "\n"


def count_cargo(blob: str, rc: int):
    matches = re.findall(r"test result: \w+\. (\d+) passed; (\d+) failed", blob)
    if not matches:
        return 0, 0, 0
    passed = sum(int(item[0]) for item in matches)
    failed = sum(int(item[1]) for item in matches)
    if rc == 0:
        return passed, passed, 0
    return passed + failed, passed, failed


def task_root(root: Path) -> Path:
    suite = os.environ.get("ARENA_SUITE", "rust")
    if suite in {"harness-v1", "harness-v2"}:
        return root / "tasks" / "rung2"
    if suite == "python":
        suite = "rust"
    return root / "tasks" / suite


def grade_text(root: Path, model_id: str, task_id: str, completion: str, timed: str, stderr: str, out: Path, code=None, protocol=None):
    base = task_root(root)
    catalog = json.loads((base / "catalog.json").read_text())
    task = next(t for t in catalog if t["id"] == task_id)
    if code is None:
        code = extract_rust(completion, task["entry"])
    out.mkdir(parents=True, exist_ok=True)
    (out / "solution.rs").write_text(code if code.strip() else "// no function extracted\n")
    grade = {
        "id": model_id,
        "task": task_id,
        "entry": task["entry"],
        "language": "rust",
        "extracted": bool(code.strip()),
        "solution_chars": len(code),
        "solution_lines": len(code.splitlines()) if code.strip() else 0,
        "tests_run": 0,
        "tests_passed": 0,
        "tests_failed": 0,
        "tests_errors": 0,
        "passed": False,
        "error": None,
        "protocol": protocol or os.environ.get("ARENA_PROTOCOL", "arena-v2"),
    }
    log = (out / "llama.log").read_text(errors="replace") if (out / "llama.log").is_file() else ""
    grade.update(measure(timed, completion, (stderr or "") + "\n" + log))
    exit_text = (out / "exit.txt").read_text(errors="replace") if (out / "exit.txt").is_file() else ""
    reason = infra_failure(timed, exit_text, completion)
    if reason:
        grade["error"] = "infra"
        grade["infra_reason"] = reason
        return grade
    if not code.strip():
        grade["error"] = "no-code"
        return grade
    crate = Path(tempfile.mkdtemp(prefix=f"rust-{task_id}-"))
    try:
        (crate / "src").mkdir()
        (crate / "tests").mkdir()
        (crate / "Cargo.toml").write_text(
            "[package]\nname = \"sol\"\nversion = \"0.1.0\"\nedition = \"2021\"\n"
        )
        (crate / "src" / "lib.rs").write_text(code)
        test_src = (base / "tests" / f"{task_id}.rs").read_text()
        (crate / "tests" / "check.rs").write_text(test_src)
        try:
            rc, out_text, err_text = run_group(
                CARGO_TEST_CMD,
                crate,
                {
                    "PATH": os.environ.get("PATH", "/usr/bin"),
                    "HOME": os.environ.get("HOME", "/tmp"),
                    "CARGO_TERM_COLOR": "never",
                },
                120,
            )
        except subprocess.TimeoutExpired:
            grade["error"] = "timeout"
            return grade
        blob = (out_text or "") + "\n" + (err_text or "")
        (out / "test-out.txt").write_text(blob)
        ran, passed, failed = count_cargo(blob, rc)
        if "test result:" not in blob:
            grade["error"] = "compile"
            return grade
        grade.update({
            "tests_run": ran,
            "tests_passed": passed,
            "tests_failed": failed,
            "passed": rc == 0 and ran > 0 and passed == ran,
        })
        return grade
    finally:
        shutil.rmtree(crate, ignore_errors=True)


def main():
    model_id, task_id = sys.argv[1], sys.argv[2]
    root = Path(__file__).resolve().parents[1]
    out = root / "results" / model_id / task_id
    completion = (out / "completion.txt").read_text(errors="replace") if (out / "completion.txt").exists() else ""
    timed = (out / "time.txt").read_text(errors="replace") if (out / "time.txt").exists() else ""
    stderr = (out / "stderr.txt").read_text(errors="replace") if (out / "stderr.txt").exists() else ""
    grade = grade_text(root, model_id, task_id, completion, timed, stderr, out)
    (out / "grade.json").write_text(json.dumps(grade, indent=2) + "\n")
    print(json.dumps({k: grade[k] for k in ("id", "task", "passed", "error", "tests_passed", "tests_run")}))


if __name__ == "__main__":
    main()
