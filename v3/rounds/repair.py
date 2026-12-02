#!/usr/bin/env python3
"""Repair prompts (protocol v3-repair-1) from earlier attempts in the same run.

    python3 -m v3.rounds.repair build --prev DIR --round R --tasks a,b \
        [--tasks-dir v3/tasks] --out messages.json
    python3 -m v3.rounds.repair export --round-dir DIR --out DIR

A task gets a repair prompt when every earlier attempt at it in this run
failed and at least one failed with compile_error or signature_mismatch. The
prompt holds the task text and signature (trusted, from the task folder), the
source of the failed attempt with the fewest rustc errors, and the
evaluator's repair-safe compiler text for that attempt. A failure on a PUBLIC
example may also be shown: those examples are already in the task text.

Nothing from the hidden test run may reach a prompt: no hidden failing input,
no hidden counts, no seed, no behaviour_hash, no free-text detail (it can
carry hidden counts). This is enforced here, in code: the prompt builder
never sees a grade record, only safe_view() of it, and safe_view() copies
fields from an allow-list and nothing else. The tests put hidden data into
every other field and check that none of it comes out.

In the workflow the allow-list is applied twice. The evaluate job of each
round runs `export`, which writes redact()ed grades (allow-listed fields
only, in grade shape) plus round.json as artifact r<N>-repair. Later rounds'
prepare and generate jobs download only those, so a generation job never
holds a grade record, the hidden seed or a behaviour_hash.
"""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.gen import prompts as P  # noqa: E402
from v3.gen.generate import MESSAGES_SCHEMA  # noqa: E402
from v3.rounds.common import ROOT, find_rounds, grade_files, read_json  # noqa: E402
from v3.schema.candidate import is_id  # noqa: E402
from v3.schema.grade import GradeError, validate_grade  # noqa: E402

REPAIR_STATUSES = ("compile_error", "signature_mismatch")
MAX_SOURCE_CHARS = 6000
MAX_DIAG_CHARS = 3000
MAX_PUBLIC_FAILURES = 2
MAX_FIELD_CHARS = 300

# The allow-list. Only these fields of a grade record are ever read for a
# prompt. Anything not named here (detail, seed, cases, behaviour_hash,
# run_hidden, timing, any new field) is never copied.
ALLOWED_IDENTITY = ("model", "task", "sample_id")          # grade["candidate"][...]
ALLOWED_TOP = ("status", "rustc_codes", "diagnostics")      # grade[...]
ALLOWED_SOURCES = ("extracted", "fixed")                    # grade["sources"][...]
ALLOWED_STAGES = {                                          # stage name -> fields
    "check": ("errors",),
    "recheck": ("errors",),
    "run_public": ("failures",),
}
ALLOWED_PUBLIC_FAILURE = ("input", "got", "want")           # run_public failures only


def _text(v, cap):
    return v[:cap] if isinstance(v, str) else None


def safe_view(grade):
    """The only form of a grade record the prompt builder may use."""
    cand = grade.get("candidate") if isinstance(grade.get("candidate"), dict) else {}
    view = {k: cand.get(k) if is_id(cand.get(k)) else None for k in ALLOWED_IDENTITY}
    for k in ALLOWED_TOP:
        view[k] = grade.get(k)
    view["status"] = view["status"] if isinstance(view["status"], str) else None
    codes = view["rustc_codes"] if isinstance(view["rustc_codes"], list) else []
    view["rustc_codes"] = [c for c in codes if isinstance(c, str) and re.fullmatch(r"E\d{4}", c)]
    view["diagnostics"] = _text(view["diagnostics"], MAX_DIAG_CHARS * 2)
    sources = grade.get("sources") if isinstance(grade.get("sources"), dict) else {}
    view["sources"] = {k: _text(sources.get(k), MAX_SOURCE_CHARS * 4) for k in ALLOWED_SOURCES}
    stages = {}
    for stage in grade.get("stages") or []:
        if not isinstance(stage, dict) or stage.get("name") not in ALLOWED_STAGES:
            continue
        stages[stage["name"]] = {k: stage.get(k) for k in ALLOWED_STAGES[stage["name"]]}
    errors = None
    for name in ("recheck", "check"):
        e = (stages.get(name) or {}).get("errors")
        if isinstance(e, int) and not isinstance(e, bool) and e >= 0:
            errors = e
            break
    view["errors"] = errors
    public = []
    for f in (stages.get("run_public") or {}).get("failures") or []:
        if isinstance(f, dict) and all(isinstance(f.get(k), str) for k in ALLOWED_PUBLIC_FAILURE):
            public.append({k: f[k][:MAX_FIELD_CHARS] for k in ALLOWED_PUBLIC_FAILURE})
    view["public_failures"] = public[:MAX_PUBLIC_FAILURES]
    return view


VIEW_SCHEMA = "v3-repair-view-1"


def redact(grade):
    """A grade-shaped record with allow-listed fields only. safe_view(redact(g)) == safe_view(g)."""
    cand = grade.get("candidate") if isinstance(grade.get("candidate"), dict) else {}
    sources = grade.get("sources") if isinstance(grade.get("sources"), dict) else {}
    out = {"schema": VIEW_SCHEMA, "candidate": {k: cand.get(k) for k in ALLOWED_IDENTITY},
           "sources": {k: sources.get(k) for k in ALLOWED_SOURCES}, "stages": []}
    for k in ALLOWED_TOP:
        out[k] = grade.get(k)
    for stage in grade.get("stages") or []:
        if isinstance(stage, dict) and stage.get("name") in ALLOWED_STAGES:
            entry = {"name": stage["name"]}
            for k in ALLOWED_STAGES[stage["name"]]:
                if k in stage:
                    entry[k] = stage[k]
            if stage["name"] == "run_public":
                entry["failures"] = [{k: f.get(k) for k in ALLOWED_PUBLIC_FAILURE}
                                     for f in stage.get("failures") or [] if isinstance(f, dict)]
            out["stages"].append(entry)
    return out


def export(round_dir, out):
    """Write round.json and views/<model>/<task>/<sample>.json (redacted grades) for later rounds."""
    round_dir, out = Path(round_dir), Path(out)
    meta = read_json(round_dir / "round.json")
    if not isinstance(meta, dict) or not isinstance(meta.get("config"), dict):
        raise ValueError("no readable round.json")
    model = meta["config"]["model"]
    out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(round_dir / "round.json", out / "round.json")
    n = 0
    for task, sid, path in grade_files(round_dir / "eval" / "grades", model):
        try:
            grade = validate_grade(read_json(path, 5_000_000))
        except GradeError:
            continue
        if (grade["candidate"]["task"], grade["candidate"]["sample_id"]) != (task, sid):
            continue
        dst = out / "views" / model / task / f"{sid}.json"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(json.dumps(redact(grade), indent=1, sort_keys=True) + "\n", encoding="utf-8")
        n += 1
    return n


def rank_key(view, round_no):
    """Fewest rustc errors first. A signature mismatch compiled on its own: 0 errors."""
    if view["status"] == "signature_mismatch":
        errors = 0
    else:
        errors = view["errors"] if view["errors"] is not None else 10_000
    return (errors, round_no, view.get("model") or "", view.get("sample_id") or "")


def choose(attempts, allow_public=False):
    """Pick the attempt to repair from [(round, view)] of one task, or (None, reason)."""
    if not attempts:
        return None, "no earlier attempts"
    if any(v["status"] == "pass" for _, v in attempts):
        return None, "already solved"
    usable = [(r, v) for r, v in attempts if v["status"] in REPAIR_STATUSES and source_of(v)]
    if allow_public and not usable:
        usable = [(r, v) for r, v in attempts if v["status"] == "wrong_answer" and v["public_failures"]
                  and source_of(v)]
    if not usable:
        return None, "no attempt failed to compile"
    r, v = min(usable, key=lambda rv: rank_key(rv[1], rv[0]))
    return v, None


def source_of(view):
    """The source the compiler text is about: the autofixed source when there is one."""
    return view["sources"].get("fixed") or view["sources"].get("extracted")


def _fence(text, lang=""):
    longest = max((len(m) for m in re.findall(r"`+", text)), default=0)
    ticks = "`" * max(3, longest + 1)
    return f"{ticks}{lang}\n{text.rstrip()}\n{ticks}"


def _cap(text, cap):
    return text if len(text) <= cap else text[:cap].rstrip() + "\n[... cut ...]"


def user_text(task, view):
    """The user message. task is a trusted task dict (prompt, signature)."""
    parts = [task["prompt"].strip(), "", "Signature:", _fence(task["signature"].strip(), "rust"), ""]
    src = _cap(source_of(view), MAX_SOURCE_CHARS)
    if view["status"] in REPAIR_STATUSES:
        what = ("did not compile" if view["status"] == "compile_error"
                else "compiled, but its function does not match the signature")
        parts += [f"An earlier try {what}. Here is that code:", _fence(src, "rust"), ""]
        diag = (view["diagnostics"] or "").strip()
        if diag:
            parts += ["Compiler output:", _fence(_cap(diag, MAX_DIAG_CHARS)), ""]
    else:
        parts += ["An earlier try gave a wrong answer. Here is that code:", _fence(src, "rust"), ""]
    if view["public_failures"]:
        parts.append("It gave a wrong answer on an example from the task text:")
        for f in view["public_failures"]:
            parts.append(f"- input: {f['input']}\n  it returned: {f['got']}\n  expected: {f['want']}")
        parts.append("")
    parts.append("Write the whole corrected function.")
    return "\n".join(parts)


def build_messages(task, view):
    return [{"role": "system", "content": P.system_text(P.REPAIR)},
            {"role": "user", "content": user_text(task, view)}]


def earlier_views(prev_root, before_round, tasks):
    """{task: [(round, safe view)]} from the grade folders of earlier rounds."""
    out = {t: [] for t in tasks}
    for r, d in find_rounds(prev_root, before=before_round).items():
        meta = read_json(d / "round.json")
        model = meta["config"]["model"]
        use_views = (d / "views").is_dir()
        base = d / "views" if use_views else d / "eval" / "grades"
        for task, sid, path in grade_files(base, model, set(tasks)):
            obj = read_json(path, 5_000_000)
            if use_views:
                if not isinstance(obj, dict) or obj.get("schema") != VIEW_SCHEMA:
                    continue
            else:
                try:
                    obj = validate_grade(obj)
                except GradeError:
                    continue
            view = safe_view(obj)
            if (view["task"], view["sample_id"]) == (task, sid):
                out[task].append((r, view))
    return out


def plan_repairs(prev_root, before_round, tasks, allow_public=False):
    """(chosen {task: view}, skipped {task: reason})."""
    chosen, skipped = {}, {}
    for task, attempts in earlier_views(prev_root, before_round, tasks).items():
        view, why = choose(attempts, allow_public)
        if view is None:
            skipped[task] = why
        else:
            chosen[task] = view
    return chosen, skipped


def messages_file(chosen, tasks_dir):
    out = {}
    for task_id, view in sorted(chosen.items()):
        task = P.load_task(Path(tasks_dir) / task_id)
        out[task_id] = build_messages(task, view)
    return {"schema": MESSAGES_SCHEMA, "protocol": P.REPAIR, "tasks": out}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--prev", required=True, type=Path, help="folder with earlier rounds' r<N>-eval artifacts")
    b.add_argument("--round", required=True, type=int, help="this round; only earlier rounds are read")
    b.add_argument("--tasks", required=True, help="comma list")
    b.add_argument("--tasks-dir", type=Path, default=ROOT / "v3" / "tasks")
    b.add_argument("--out", required=True, type=Path)
    e = sub.add_parser("export")
    e.add_argument("--round-dir", required=True, type=Path)
    e.add_argument("--out", required=True, type=Path)
    args = ap.parse_args(argv)
    if args.cmd == "export":
        print(json.dumps({"views": export(args.round_dir, args.out)}))
        return 0
    tasks = [t for t in args.tasks.split(",") if t]
    if not all(is_id(t) for t in tasks):
        ap.error("bad task id")
    chosen, skipped = plan_repairs(args.prev, args.round, tasks)
    args.out.write_text(json.dumps(messages_file(chosen, args.tasks_dir), indent=1, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    print(json.dumps({"repair": sorted(chosen), "skipped": skipped}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
