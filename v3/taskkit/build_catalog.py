#!/usr/bin/env python3
"""Write v3/tasks/catalog.json: one entry per task plus hashes.

task_hash is SHA-256 over every file in the task directory, in sorted order
of their paths relative to the task directory (with / as separator). For
each file it hashes: the path, a 0 byte, the file length in decimal, a 0
byte, then the file bytes. Hidden files and __pycache__ are skipped.

Every task.json must set family to one of text, numeric or state (the set
builder groups tasks by it) and subfamily to a finer free-form label.

kit_hash covers the taskkit files that decide how a task is run and judged
(common.rs, runner_main.rs, judge_main.rs, materialize.py), in the same way.

suite_hash is SHA-256 over the lines "kit <kit_hash>" and then
"<id> <task_hash>" for each task in id order, each line ending with \\n.

Usage:
    build_catalog.py [--tasks-dir DIR] [--out PATH] [--check]

--check exits 1 when the file on disk differs from what would be written.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT_FILES = ("common.rs", "runner_main.rs", "judge_main.rs", "materialize.py")
FAMILIES = ("text", "numeric", "state")


def hash_files(root: Path, rel_paths: list[str]) -> str:
    h = hashlib.sha256()
    for rel in sorted(rel_paths):
        data = (root / rel).read_bytes()
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(str(len(data)).encode("ascii"))
        h.update(b"\0")
        h.update(data)
    return h.hexdigest()


def task_files(task_dir: Path) -> list[str]:
    out = []
    for p in task_dir.rglob("*"):
        rel = p.relative_to(task_dir)
        if not p.is_file() or any(part.startswith(".") or part == "__pycache__" for part in rel.parts):
            continue
        out.append(rel.as_posix())
    return out


def build(tasks_dir: Path) -> dict:
    tasks = []
    for d in sorted(p for p in tasks_dir.iterdir() if (p / "task.json").is_file()):
        meta = json.loads((d / "task.json").read_text(encoding="utf-8"))
        if meta.get("id") != d.name:
            raise ValueError(f"{d}: task.json id {meta.get('id')!r} does not match the directory name")
        if meta.get("family") not in FAMILIES:
            raise ValueError(f"{d}: family {meta.get('family')!r} is not one of {', '.join(FAMILIES)}")
        sub = meta.get("subfamily")
        if not isinstance(sub, str) or not sub:
            raise ValueError(f"{d}: task.json needs a non-empty subfamily")
        tasks.append({
            "id": meta["id"],
            "family": meta["family"],
            "subfamily": sub,
            "version": meta["version"],
            "task_hash": hash_files(d, task_files(d)),
        })
    kit_hash = hash_files(HERE, list(KIT_FILES))
    lines = [f"kit {kit_hash}\n"] + [f"{t['id']} {t['task_hash']}\n" for t in tasks]
    suite_hash = hashlib.sha256("".join(lines).encode("utf-8")).hexdigest()
    return {"suite_hash": suite_hash, "kit_hash": kit_hash, "tasks": tasks}


def render(catalog: dict) -> str:
    return json.dumps(catalog, indent=2) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tasks-dir", default=str(HERE.parent / "tasks"))
    ap.add_argument("--out", help="default: TASKS_DIR/catalog.json")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    tasks_dir = Path(a.tasks_dir)
    out = Path(a.out) if a.out else tasks_dir / "catalog.json"
    text = render(build(tasks_dir))
    if a.check:
        if not out.exists() or out.read_text(encoding="utf-8") != text:
            print(f"{out} is out of date; run build_catalog.py", file=sys.stderr)
            return 1
        return 0
    out.write_text(text, encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
