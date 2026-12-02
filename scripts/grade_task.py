#!/usr/bin/env python3
"""Grade one saved completion. Test failures are data, not a crash of this script."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_solution import extract  # noqa: E402
from metrics import infra_failure, measure  # noqa: E402


def count_tests(blob: str, rc: int):
    ran_m = re.search(r"Ran (\d+) tests?", blob)
    ran = int(ran_m.group(1)) if ran_m else 0
    failures = int(re.search(r"failures=(\d+)", blob).group(1)) if re.search(r"failures=(\d+)", blob) else 0
    errors = int(re.search(r"errors=(\d+)", blob).group(1)) if re.search(r"errors=(\d+)", blob) else 0
    if rc == 0:
        return ran, ran, 0, 0
    return ran, max(0, ran - failures - errors), failures, errors


def main():
    model_id, task_id = sys.argv[1], sys.argv[2]
    root = Path(__file__).resolve().parents[1]
    catalog = json.loads((root / "tasks" / "catalog.json").read_text())
    task = next(t for t in catalog if t["id"] == task_id)
    out = root / "results" / model_id / task_id
    out.mkdir(parents=True, exist_ok=True)
    completion = (out / "completion.txt").read_text(errors="replace") if (out / "completion.txt").exists() else ""
    timed = (out / "time.txt").read_text(errors="replace") if (out / "time.txt").exists() else ""
    stderr = (out / "stderr.txt").read_text(errors="replace") if (out / "stderr.txt").exists() else ""
    code = extract(completion, task["entry"])
    solution = out / "solution.py"
    solution.write_text(code if code.strip() else "# no function extracted\n")

    grade = {
        "id": model_id,
        "task": task_id,
        "entry": task["entry"],
        "language": "python",
        "extracted": bool(code.strip()),
        "solution_chars": len(code),
        "solution_lines": len(code.splitlines()) if code.strip() else 0,
        "tests_run": 0,
        "tests_passed": 0,
        "tests_failed": 0,
        "tests_errors": 0,
        "passed": False,
        "error": None,
        "protocol": "arena-v2",
    }
    log = (out / "llama.log").read_text(errors="replace") if (out / "llama.log").exists() else ""
    grade.update(measure(timed, completion, stderr + "\n" + log))
    exit_path = out / "exit.txt"
    exit_text = exit_path.read_text(errors="replace") if exit_path.exists() else ""
    reason = infra_failure(timed, exit_text, completion)
    if reason:
        grade["error"] = "infra"
        grade["infra_reason"] = reason
    elif not code.strip():
        grade["error"] = "no-code"
    else:
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin"),
            "SOLUTION_PATH": str(solution),
            "PYTHONDONTWRITEBYTECODE": "1",
            "HOME": os.environ.get("HOME", "/tmp"),
            "LANG": os.environ.get("LANG", "C.UTF-8"),
        }
        try:
            proc = subprocess.run(
                [sys.executable, str(root / "tasks" / "tests" / f"{task_id}.py")],
                env=env,
                capture_output=True,
                text=True,
                timeout=20,
                cwd="/tmp",
            )
            blob = (proc.stdout or "") + "\n" + (proc.stderr or "")
            (out / "test-out.txt").write_text(blob)
            ran, passed, failed, errors = count_tests(blob, proc.returncode)
            grade.update({
                "tests_run": ran,
                "tests_passed": passed,
                "tests_failed": failed,
                "tests_errors": errors,
                "passed": ran > 0 and passed == ran and proc.returncode == 0,
            })
            if not grade["passed"] and not blob.strip():
                grade["error"] = f"test-exit-{proc.returncode}"
        except subprocess.TimeoutExpired:
            grade["error"] = "timeout"

    (out / "grade.json").write_text(json.dumps(grade, indent=2) + "\n")
    print(json.dumps(grade))


if __name__ == "__main__":
    main()
