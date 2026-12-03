#!/usr/bin/env python3
"""What became of the kept mutants on a newer commit of the target. No model.

Moving the pin is the normal path: a cargo-mutants survey of the new
commit, extract_tasks.py, triage.py, prefilter.py, then the plan. This
module adds three things around it:

    # cargo-mutants filters for every mutant the target's own missed-mutant lock
    # lists (a full-workspace cargo-mutants result the project keeps current):
    python3 -m v3.realwork.refresh filters --package PKG --from-lock TARGET/locks/mutants-missed.lock

    # cargo-mutants filters for the old kept mutants (file and description, any line),
    # for a quick re-check of just those on the new commit:
    python3 -m v3.realwork.refresh filters --package PKG [--triage T] [--tasks T]
    #   cargo mutants -p PKG -j 2 --copy-vcs true --output OUT/PKG $(python3 -m ... filters --package PKG) -- -j 2

    # the fate of every old kept mutant, from cargo-mutants outcomes on the new commit:
    python3 -m v3.realwork.refresh fate --old-tasks OLD.jsonl --old-triage OLD_TRIAGE.json \
        --mutants-out OUT/a/mutants.out [...] --new-tasks NEW.jsonl --new-src NEW_CHECKOUT \
        --new-commit SHA --report data/refresh.json [--focus id,id,...]

`fate` pairs every old kept mutant with the mutant of the same file and
description on the new commit (cargo-mutants names carry the line, which
moves), whose mutated line has the same text; with several such sites, the
nearest offset inside the function wins. Fates:
  survives            the crate's own tests still miss it; same function text
  survives_changed    still missed, but the function text changed
  killed_by_own_tests the crate's own tests now catch it (cargo-mutants: caught)
  unviable, timeout   cargo-mutants outcome on the new commit
  gone                no mutant with that file, description and line text
                      exists any more (the code changed)
"""
import argparse
import json
import re
import shlex
import sys
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
NAME_RE = re.compile(r"^(?P<file>.*?):(?P<line>\d+):(?P<col>\d+): (?P<desc>.*)$")
OUTCOME = {"MissedMutant": "survives", "CaughtMutant": "killed_by_own_tests", "Unviable": "unviable",
           "Timeout": "timeout"}


def split_name(name):
    m = NAME_RE.match(name)
    if not m:
        raise ValueError(f"not a cargo-mutants name: {name}")
    return m.group("file"), int(m.group("line")), m.group("desc")


def rx_escape(text):
    """Escape like Rust's regex::escape (cargo-mutants uses the regex crate)."""
    return "".join("\\" + ch if ch in "\\.+*?()|[]{}^$#&-~" else ch for ch in text)


def load_jsonl(path):
    return {r["id"]: r for r in (json.loads(x) for x in Path(path).read_text().splitlines() if x.strip())}


def filters(old_tasks, kept_ids, package):
    """cargo-mutants --re arguments, one per kept mutant of `package` (line and column left open)."""
    seen, out = set(), []
    for tid in kept_ids:
        rec = old_tasks[tid]
        if rec["package"] != package:
            continue
        f, _line, desc = split_name(rec["mutant_name"])
        rx = "^" + rx_escape(f) + r":\d+:\d+: " + rx_escape(desc) + "$"
        if rx not in seen:
            seen.add(rx)
            out.append(rx)
    return out


def lock_filters(lock_text, crate_dir):
    """cargo-mutants --re arguments for every mutant a missed-mutant lock lists under crate_dir/."""
    seen, out = set(), []
    for line in lock_text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 3 or not parts[0].startswith(crate_dir.rstrip("/") + "/"):
            continue
        rx = "^" + rx_escape(parts[0]) + r":\d+:\d+: " + rx_escape(parts[2]) + "$"
        if rx not in seen:
            seen.add(rx)
            out.append(rx)
    return out


def load_outcomes(mutants_out):
    """[(mutant scenario dict, outcome summary)] from one cargo-mutants output dir."""
    data = json.loads((Path(mutants_out) / "outcomes.json").read_text())
    out = []
    for o in data["outcomes"]:
        sc = o.get("scenario")
        if isinstance(sc, dict) and "Mutant" in sc:
            out.append((sc["Mutant"], o.get("summary")))
    return out


def _line_text(src_root, mutant):
    if src_root is None:
        return None
    try:
        lines = (Path(src_root) / mutant["file"]).read_text(encoding="utf-8").split("\n")
        return lines[mutant["span"]["start"]["line"] - 1].strip()
    except (OSError, IndexError):
        return None


def _fn_exists(src_root, relfile, name):
    try:
        text = (Path(src_root) / relfile).read_text(encoding="utf-8")
    except OSError:
        return False
    return re.search(r"\bfn\s+" + re.escape(name) + r"\b", text) is not None


def match(old_tasks, kept_ids, outcomes, new_tasks, new_src=None):
    """Pair each old kept mutant with a new one. Returns (fates by old id, new record id by old id)."""
    by_key = {}
    for mutant, summary in outcomes:
        f, line, desc = split_name(mutant["name"])
        by_key.setdefault((f, desc), []).append((mutant, summary))
    new_by_name = {r["mutant_name"]: r for r in new_tasks.values()}
    fates, pairs, taken = {}, {}, set()
    for tid in kept_ids:
        old = old_tasks[tid]
        f, line, desc = split_name(old["mutant_name"])
        cands = [c for c in by_key.get((f, desc), []) if c[0]["name"] not in taken]
        old_text = next((ln.strip() for ln in old["mutated_before"] if ln.strip()), "")
        old_off = old["line"] - old["function_span"][0]
        if new_src is not None:
            same = [c for c in cands if _line_text(new_src, c[0]) == old_text]
        else:
            same = cands
        if not same:
            fates[tid] = {"fate": "gone", "old": old["mutant_name"],
                          "why": ("no mutant with the same file, description and line text"
                                  + ("" if new_src is None or _fn_exists(new_src, f, old["function_short_name"])
                                     else f"; fn {old['function_short_name']} is no longer in {f}"))}
            continue

        def offset(c):
            fn = c[0].get("function") or {}
            start = ((fn.get("span") or {}).get("start") or {}).get("line")
            return abs((c[0]["span"]["start"]["line"] - start) - old_off) if start else 10 ** 6
        mutant, summary = min(same, key=offset)
        taken.add(mutant["name"])
        fate = OUTCOME.get(summary, summary or "unknown")
        entry = {"fate": fate, "old": old["mutant_name"], "new": mutant["name"]}
        if new_src is not None:
            # killed with the function text unchanged: the project's new tests did it, not a code change
            try:
                entry["function_unchanged"] = old["function_source"] in (Path(new_src) / f).read_text(encoding="utf-8")
            except OSError:
                entry["function_unchanged"] = False
        if fate == "survives":
            rec = new_by_name.get(mutant["name"])
            if rec is None:
                entry.update(fate="gone", why="survives, but the extractor made no record (no function around it)")
            else:
                pairs[tid] = rec["id"]
                entry["new_id"] = rec["id"]
                if rec["function_source"] != old["function_source"]:
                    entry["fate"] = "survives_changed"
        fates[tid] = entry
    return fates, pairs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("filters")
    f.add_argument("--package", required=True)
    f.add_argument("--tasks", type=Path, default=DATA / "tasks.jsonl")
    f.add_argument("--triage", type=Path, default=DATA / "triage.json")
    f.add_argument("--from-lock", type=Path, default=None,
                   help="instead: the target's missed-mutant lock (locks/mutants-missed.lock, tab-separated "
                        "file, function, mutation, hash): one filter per listed mutant of the package")
    f.add_argument("--crate-dir", default=None, help="with --from-lock: the package's directory, e.g. crates/flynn")
    m = sub.add_parser("fate")
    m.add_argument("--old-tasks", type=Path, required=True)
    m.add_argument("--old-triage", type=Path, required=True)
    m.add_argument("--mutants-out", type=Path, action="append", required=True)
    m.add_argument("--new-tasks", type=Path, required=True, help="extract_tasks.py output on the new commit")
    m.add_argument("--new-src", type=Path, required=True, help="target checkout at the new commit")
    m.add_argument("--new-commit", required=True)
    m.add_argument("--report", type=Path, required=True)
    m.add_argument("--focus", default="", help="old ids to list first in the report (e.g. a previous run's pick)")
    args = ap.parse_args(argv)
    if args.cmd == "filters":
        if args.from_lock:
            rx = lock_filters(args.from_lock.read_text(encoding="utf-8"), args.crate_dir or f"crates/{args.package}")
        else:
            tri = json.loads(args.triage.read_text())
            rx = filters(load_jsonl(args.tasks), [k["id"] for k in tri["kept"]], args.package)
        print(" ".join("--re " + shlex.quote(x) for x in rx))
        return 0
    old_tri = json.loads(args.old_triage.read_text())
    kept = [k["id"] for k in old_tri["kept"]]
    old_tasks = load_jsonl(args.old_tasks)
    outcomes, seen = [], set()
    for mo in args.mutants_out:
        for mutant, summary in load_outcomes(mo):
            if mutant["name"] not in seen:  # the same mutant from two runs counts once
                seen.add(mutant["name"])
                outcomes.append((mutant, summary))
    new_tasks = load_jsonl(args.new_tasks)
    fates, pairs = match(old_tasks, kept, outcomes, new_tasks, args.new_src)
    focus = [x for x in args.focus.split(",") if x]
    report = {
        "schema": "v3-mutant-refresh-1", "old_commit": old_tri.get("commit"), "new_commit": args.new_commit,
        "method": ("cargo-mutants outcomes on the new commit; each old kept mutant is paired with the mutant of "
                   "the same file and description whose mutated line has the same text (nearest offset inside "
                   "the function when there are several)"),
        "counts": dict(sorted(Counter(v["fate"] for v in fates.values()).items())),
        "killed_with_function_unchanged": sum(1 for v in fates.values()
                                              if v["fate"] == "killed_by_own_tests" and v.get("function_unchanged")),
        "focus": {t: fates[t] for t in focus if t in fates},
        "fates": fates,
    }
    args.report.write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps({"counts": report["counts"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
