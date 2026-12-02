#!/usr/bin/env python3
"""Fill timing fields on grades that were saved before the clock parser was fixed.

Does not re-run tests and does not invent token counts. Reads time.txt,
completion.txt and stderr.txt next to each grade.json.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from metrics import companion_text, measure  # noqa: E402


def enrich(task_dir: Path, protocol: str):
    path = task_dir / "grade.json"
    if not path.is_file():
        return False
    grade = json.loads(path.read_text())
    if str(grade.get("protocol", "")).startswith("harness"):
        return False
    timed = (task_dir / "time.txt").read_text(errors="replace") if (task_dir / "time.txt").is_file() else ""
    completion = (task_dir / "completion.txt").read_text(errors="replace") if (task_dir / "completion.txt").is_file() else ""
    stderr = companion_text(task_dir)
    grade.update(measure(timed, completion, stderr))
    grade["protocol"] = grade.get("protocol") or protocol
    path.write_text(json.dumps(grade, indent=2) + "\n")
    return True


def main():
    root = Path(sys.argv[1])
    protocol = sys.argv[2] if len(sys.argv) > 2 else "arena-v1"
    n = 0
    for path in root.rglob("grade.json"):
        if enrich(path.parent, protocol):
            n += 1
    print(f"regraded {n}")
    if n == 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
