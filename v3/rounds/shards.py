#!/usr/bin/env python3
"""Join the generation shards of one round into one incoming folder.

    python3 -m v3.rounds.shards merge --shards DIR --model ID --out DIR

Each shard artifact (r<N>-cand-s<i>) holds candidates/<model>/... and
gen/<model>/generation.json for its part of the task list. Candidate files
are copied as they are (identity-checked names only, no links, size capped).
A candidate path that two shards both wrote is a conflict: neither copy is
kept, so the evaluator sees a gap instead of a guess. The shards'
generation.json files are combined into one: wall_s, totals and per_request
are summed or joined (wall_s is then runner-seconds over all shards), the
rest is taken from the first shard, and every shard is listed under "shards".
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.rounds.common import read_json  # noqa: E402
from v3.schema.candidate import is_id  # noqa: E402

MAX_CANDIDATE_BYTES = 2_500_000


def shard_dirs(root):
    """Folders that hold a shard (candidates/ or gen/ inside): root itself or its children."""
    root = Path(root)
    out = []
    if (root / "candidates").is_dir() or (root / "gen").is_dir():
        out.append(root)
    if root.is_dir():
        for d in sorted(root.iterdir()):
            if d.is_dir() and not d.is_symlink() and ((d / "candidates").is_dir() or (d / "gen").is_dir()):
                out.append(d)
    return out


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def combine_generation(docs):
    """One generation.json from several shards' (already parsed) files."""
    docs = [d for d in docs if isinstance(d, dict)]
    if not docs:
        return None
    out = dict(docs[0])
    out["wall_s"] = round(sum(d["wall_s"] for d in docs if _num(d.get("wall_s"))), 3)
    out["tasks"] = [t for d in docs for t in (d.get("tasks") or []) if is_id(t)]
    out["per_request"] = [r for d in docs for r in (d.get("per_request") or []) if isinstance(r, dict)]
    totals = {}
    for d in docs:
        for k, v in (d.get("totals") or {}).items():
            if k == "by_stop_reason" and isinstance(v, dict):
                acc = totals.setdefault(k, {})
                for reason, n in v.items():
                    if _num(n):
                        acc[reason] = acc.get(reason, 0) + n
            elif _num(v):
                totals[k] = totals.get(k, 0) + v
    out["totals"] = totals
    out["server_error"] = next((d.get("server_error") for d in docs if d.get("server_error")), None)
    out["shards"] = [{"wall_s": d.get("wall_s"), "tasks": d.get("tasks"), "arch": d.get("arch"),
                      "server_error": d.get("server_error"),
                      "cpu": (d.get("machine") or {}).get("cpu") if isinstance(d.get("machine"), dict) else None}
                     for d in docs]
    return out


def merge(shards_root, model, out):
    if not is_id(model):
        raise ValueError("bad model id")
    out = Path(out)
    seen, conflicts, skipped, copied = {}, set(), [], 0
    docs, prompts = [], {}
    for sd in shard_dirs(shards_root):
        base = sd / "candidates" / model
        if base.is_dir():
            for f in sorted(base.rglob("*")):
                if f.is_dir() and not f.is_symlink():
                    continue
                rel = f.relative_to(base).parts
                ok = (len(rel) == 2 and is_id(rel[0]) and rel[1].endswith(".json") and is_id(rel[1][:-5])
                      and f.is_file() and not f.is_symlink() and f.stat().st_size <= MAX_CANDIDATE_BYTES)
                if not ok:
                    skipped.append(f"{sd.name}/{'/'.join(rel)}")
                    continue
                key = rel
                if key in seen:
                    conflicts.add(key)
                else:
                    seen[key] = f
        g = read_json(sd / "gen" / model / "generation.json")
        if g is not None:
            docs.append(g)
        pdir = sd / "gen" / model / "prompts"
        if pdir.is_dir():
            for p in sorted(pdir.glob("*.txt")):
                if is_id(p.stem) and p.is_file() and not p.is_symlink() and p.stat().st_size <= 1_000_000:
                    prompts.setdefault(p.name, p)
    for key, src in sorted(seen.items()):
        if key in conflicts:
            continue
        dst = out / "candidates" / model / key[0] / key[1]
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        copied += 1
    gen = combine_generation(docs)
    gdir = out / "gen" / model
    gdir.mkdir(parents=True, exist_ok=True)
    if gen is not None:
        (gdir / "generation.json").write_text(json.dumps(gen, indent=1, sort_keys=True) + "\n")
    for name, src in prompts.items():
        (gdir / "prompts").mkdir(exist_ok=True)
        shutil.copyfile(src, gdir / "prompts" / name)
    return {"copied": copied, "conflicts": sorted("/".join(k) for k in conflicts), "skipped": skipped[:50],
            "shards": len(docs)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("merge")
    m.add_argument("--shards", required=True, type=Path)
    m.add_argument("--model", required=True)
    m.add_argument("--out", required=True, type=Path)
    args = ap.parse_args(argv)
    print(json.dumps(merge(args.shards, args.model, args.out), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
