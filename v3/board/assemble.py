#!/usr/bin/env python3
"""Copy the files a run publishes into results/v3/<run_id>/, and nothing else.

    python3 -m v3.board.assemble --incoming DIR --results DIR --dest DIR

DIR given as --incoming holds candidates/ and gen/ from the generation
artifacts. DIR given as --results holds the evaluate job output: grades/,
evaluation.json, completeness.json, expected.json and board/. Only files
with the expected names and shapes are copied. Links, odd names and large
files are skipped and listed.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.schema.candidate import is_id  # noqa: E402

MAX_BYTES = 2_500_000
TOP_FILES = ("evaluation.json", "completeness.json", "expected.json")
BOARD_FILES = ("board.json", "board.md", "manifest.json")


def _ok_file(path):
    return path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_BYTES


def plan_copies(incoming, results):
    """Return (list of (src, rel dest)), list of skipped rel paths)."""
    copies, skipped = [], []

    def walk(base, prefix, depth, last_ok):
        if not base.is_dir():
            return
        for path in sorted(base.rglob("*")):
            if path.is_dir() and not path.is_symlink():
                continue
            rel = path.relative_to(base)
            parts = rel.parts
            good = (len(parts) == depth and all(is_id(p) for p in parts[:-1]) and last_ok(parts[-1])
                    and _ok_file(path))
            (copies.append((path, f"{prefix}/{rel.as_posix()}")) if good
             else skipped.append(f"{prefix}/{rel.as_posix()}"))

    def json_id(name):
        return name.endswith(".json") and is_id(name[:-5])

    walk(incoming / "candidates", "candidates", 3, json_id)
    gen = incoming / "gen"
    if gen.is_dir():
        for path in sorted(gen.rglob("*")):
            if path.is_dir() and not path.is_symlink():
                continue
            parts = path.relative_to(gen).parts
            good = _ok_file(path) and is_id(parts[0]) and (
                parts[1:] == ("generation.json",)
                or (len(parts) == 3 and parts[1] == "prompts" and parts[2].endswith(".txt") and is_id(parts[2][:-4])))
            rel = "gen/" + "/".join(parts)
            (copies.append((path, rel)) if good else skipped.append(rel))
    walk(results / "grades", "grades", 3, json_id)
    for name in TOP_FILES:
        if _ok_file(results / name):
            copies.append((results / name, name))
    for name in BOARD_FILES:
        if _ok_file(results / "board" / name):
            copies.append((results / "board" / name, name))
    return copies, skipped


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--incoming", required=True, type=Path)
    ap.add_argument("--results", required=True, type=Path)
    ap.add_argument("--dest", required=True, type=Path)
    args = ap.parse_args(argv)
    copies, skipped = plan_copies(args.incoming, args.results)
    for src, rel in copies:
        dst = args.dest / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    print(json.dumps({"copied": len(copies), "skipped": skipped[:50]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
