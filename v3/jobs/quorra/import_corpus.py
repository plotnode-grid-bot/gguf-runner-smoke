#!/usr/bin/env python3
"""Copy a delivered QUORRA corpus into corpora/<name> for use in this public repo.

A corpus arrives only from the FlynnOS lead, already privacy-checked. This tool adds
one more belt: literal replacements given on the command line (for example a person's
first name -> a role word), then a refusal if anything that looks like an e-mail
address, an @handle, a token or a home path is still in the text. The words being
replaced are never written to disk here; provenance.json records only how many
replacements were made and what they were replaced with.

    import_corpus.py --src <delivered dir> --name E7 --replace 'Name=the Owner'

Only reqs.md, scenarios.json, answers-*.json and disputed.json are copied.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

CORPORA = Path(__file__).resolve().parent / "corpora"
WANTED = ("reqs.md", "scenarios.json", "disputed.json")
LEFTOVER = [
    ("e-mail address", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}")),
    ("@handle", re.compile(r"(?<![A-Za-z0-9])@[A-Za-z0-9][A-Za-z0-9_-]{2,}")),
    ("home path", re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+")),
    ("token-like string", re.compile(r"\b(?:gh[pousr]_|github_pat_|sk-|hf_|AKIA)[A-Za-z0-9_-]{8,}")),
    ("phone-like number", re.compile(r"(?<!\d)\+?\d[\d ()-]{8,}\d(?!\d)")),
]


def replacer(pairs):
    counts = [0] * len(pairs)

    def fix(text):
        for i, (old, new) in enumerate(pairs):
            def one(m, new=new, i=i):
                counts[i] += 1
                before = m.string[:m.start()].rstrip()
                start = not before or before[-1] in ".!?:"
                return new[:1].upper() + new[1:] if start else new
            text = re.sub(re.escape(old), one, text)
        return text
    return fix, counts


def walk(obj, fix):
    if isinstance(obj, str):
        return fix(obj)
    if isinstance(obj, list):
        return [walk(x, fix) for x in obj]
    if isinstance(obj, dict):
        return {k: walk(v, fix) for k, v in obj.items()}
    return obj


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", required=True, type=Path)
    ap.add_argument("--name", required=True)
    ap.add_argument("--replace", action="append", default=[], metavar="OLD=NEW")
    ap.add_argument("--dest-root", type=Path, default=CORPORA)
    args = ap.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,40}", args.name):
        raise SystemExit("bad corpus name")
    pairs = []
    for item in args.replace:
        old, sep, new = item.partition("=")
        if not sep or not old or not new:
            raise SystemExit("--replace needs OLD=NEW")
        pairs.append((old, new))
    fix, counts = replacer(pairs)
    files = [args.src / n for n in WANTED if (args.src / n).exists()] + sorted(args.src.glob("answers-*.json"))
    out, sources = {}, {}
    for f in files:
        raw = f.read_bytes()
        sources[f.name] = hashlib.sha256(raw).hexdigest()
        text = raw.decode("utf-8")
        if f.suffix == ".json":
            out[f.name] = json.dumps(walk(json.loads(text), fix), indent=1, ensure_ascii=False) + "\n"
        else:
            out[f.name] = "\n".join(fix(line) for line in text.split("\n"))
    problems = []
    for name, text in out.items():
        for old, _ in pairs:
            if old.lower() in text.lower():
                problems.append(f"{name}: a replaced word is still present in another spelling")
        for what, rx in LEFTOVER:
            if rx.search(text):
                problems.append(f"{name}: {what}")
    if problems:
        raise SystemExit("refused, nothing written:\n  " + "\n  ".join(sorted(set(problems))))
    dest = args.dest_root / args.name
    dest.mkdir(parents=True, exist_ok=True)
    for name, text in out.items():
        (dest / name).write_text(text, encoding="utf-8")
    (dest / "provenance.json").write_text(json.dumps({
        "name": args.name, "delivered_by": "FlynnOS lead",
        "source_sha256": sources,
        "replacements": [{"replaced_with": new, "count": n} for (_, new), n in zip(pairs, counts)],
        "note": "Replacements are meaning-preserving renames of a person to a role word. "
                "Labels, ids and scenario order are unchanged."}, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {dest} ({len(out)} files); replacements: {counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
