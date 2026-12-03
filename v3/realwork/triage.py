#!/usr/bin/env python3
"""Scripted triage of surviving mutants, before any generation. No model.

    python3 -m v3.realwork.triage --tasks data/tasks.jsonl --src TARGET_CHECKOUT \
        --missed data/missed_*.txt --equivalent data/equivalent.json --out data/triage.json

Drops, each with a reason:
  const_initialiser   a survivor with no task record (cargo-mutants listed it,
                      but it sits in a const initialiser, not in a function)
  test_or_generated   classify.py: test, example, testkit or generated code
  needs_io            classify.py: the function or a same-file helper it calls
                      touches files, processes, the clock or stdio, or it is
                      CLI code in main.rs
  equivalent          listed in equivalent.json (shown equivalent by hand)
  comment_or_format   the diff changes only comments or whitespace

Everything else is kept, with the facts the plan uses to pick a first set:
crate, file, genre, function length, prompt size, how many survivors share
the line, and whether a hand-written killing test exists (examples/).

The target checkout is read only to find same-file I/O helpers (classify.py).
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.realwork import prompts as PR  # noqa: E402
import classify  # noqa: E402  (flat module, on sys.path through v3.realwork)

HERE = Path(__file__).resolve().parent
DROP_REASONS = ("const_initialiser", "test_or_generated", "needs_io", "equivalent", "comment_or_format")


def code_only(lines):
    """Join lines, drop comments and whitespace outside string literals."""
    text = re.sub(r"/\* ~ changed by cargo-mutants ~ \*/", "", "\n".join(lines))
    return _strip_comments(text)


def _strip_comments(text):
    out, i, n = [], 0, len(text)
    while i < n:
        if text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
        elif text[i] == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            out.append(text[i:j + 1])
            i = j + 1
        else:
            if not text[i].isspace():
                out.append(text[i])
            i += 1
    return "".join(out)


def comment_or_format_only(rec):
    return code_only(rec["mutated_before"]) == code_only(rec["mutated_after"])


def proven_ids(recs, manifest_path=HERE / "examples" / "manifest.json"):
    """Task ids with a hand-written test that accept.py accepted. The manifest
    names mutants by file:line:col text, which can match another mutant once
    the target moves on; a match also needs the test to call the record's
    function."""
    out = {}
    manifest_path = Path(manifest_path)
    for case in json.loads(manifest_path.read_text()):
        if case["expect"] != "accepted":
            continue
        test = (manifest_path.parent / case["test"]).read_text(encoding="utf-8")
        hit = [r for r in recs if case["mutant"] in r["mutant_name"]]
        if len(hit) == 1 and re.search(r"\b" + re.escape(hit[0]["function_short_name"]) + r"\b", test):
            out[hit[0]["id"]] = case["test"]
    return out


def load_missed(paths):
    names = []
    for p in paths:
        names += [ln.strip() for ln in Path(p).read_text().splitlines() if ln.strip()]
    return names


def triage(recs, src_root, missed=(), equivalent=None, io_by_file=None):
    equivalent = equivalent or {}
    if io_by_file is None:
        io_by_file = {r["file"]: classify.io_functions(str(src_root), r["file"]) for r in recs}
    names = {r["mutant_name"] for r in recs}
    dropped = [{"mutant": m, "reason": "const_initialiser",
                "detail": "no enclosing function (const initialiser); the extractor made no record"}
               for m in missed if m not in names]
    per_line = collections.Counter((r["file"], r["line"]) for r in recs)
    proven = proven_ids(recs)
    kept = []
    for r in recs:
        cls = classify.classify(r, io_by_file.get(r["file"], set()))
        base = {"id": r["id"], "mutant": r["mutant_name"]}
        if cls == "test_or_generated":
            dropped.append(dict(base, reason="test_or_generated", detail="mutant in test or generated code"))
            continue
        if cls == "needs_io":
            why = "CLI code in main.rs" if r["features"]["in_main_rs"] else \
                "touches I/O: " + (", ".join(r["features"]["touches_io"]) or "calls a same-file I/O helper")
            dropped.append(dict(base, reason="needs_io", detail=why))
            continue
        if r["id"] in equivalent:
            dropped.append(dict(base, reason="equivalent", detail=equivalent[r["id"]]))
            continue
        if comment_or_format_only(r):
            dropped.append(dict(base, reason="comment_or_format", detail="diff changes only comments or whitespace"))
            continue
        msgs = PR.build_messages(r)
        kept.append({
            "id": r["id"], "package": r["package"], "file": r["file"], "line": r["line"],
            "function": r["function_name"], "genre": r["mutant_genre"], "class": cls,
            "fn_lines": r["features"]["fn_lines"], "placement": r["context"]["placement"]["kind"],
            "prompt_tokens": sum(PR.est_tokens(m["content"]) for m in msgs),
            "same_line": per_line[(r["file"], r["line"])],
            "proven_by": proven.get(r["id"]),
            "mutant": r["mutant_name"].split(": ", 1)[-1],
        })
    counts = collections.Counter(d["reason"] for d in dropped)
    return {"schema": "v3-mutant-triage-1", "kept": kept, "dropped": dropped,
            "counts": {"kept": len(kept), **{k: counts.get(k, 0) for k in DROP_REASONS}}}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tasks", type=Path, default=HERE / "data" / "tasks.jsonl")
    ap.add_argument("--src", type=Path, required=True, help="target checkout at the pinned commit")
    ap.add_argument("--missed", type=Path, nargs="*", default=sorted((HERE / "data").glob("missed_*.txt")))
    ap.add_argument("--equivalent", type=Path, default=HERE / "data" / "equivalent.json")
    ap.add_argument("--target", type=Path, default=HERE / "data" / "target.json")
    ap.add_argument("--out", type=Path, default=HERE / "data" / "triage.json")
    args = ap.parse_args(argv)
    recs = list(PR.load_records(args.tasks).values())
    eq = {k: v for k, v in json.loads(args.equivalent.read_text()).items() if not k.startswith("_")}
    result = triage(recs, args.src, load_missed(args.missed), eq)
    result["commit"] = json.loads(args.target.read_text())["commit"]
    args.out.write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result["counts"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
