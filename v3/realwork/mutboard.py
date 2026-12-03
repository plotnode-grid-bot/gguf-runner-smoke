#!/usr/bin/env python3
"""Board for the mutant-killer job, and the files a run publishes.

    python3 -m v3.realwork.mutboard build --grades DIR --candidates DIR --gen DIR --expected FILE \
        --evaluation FILE --out DIR [--run-id ID] [--sha SHA]
    python3 -m v3.realwork.mutboard assemble --incoming DIR --results DIR --dest DIR

build writes OUT/board.md, OUT/board.json and OUT/accepted/<model>/<task>/<sample>.rs.txt
(the accepted tests, as plain files; nothing here ever pushes them anywhere).

Per model:
  - killed mutants at pass@k: a mutant counts at k when any of samples
    s0..s(k-1) was accepted. pass@1 is the temperature 0 sample. Each rate
    has a Wilson 95% interval.
  - killed mutants and accepted tests per generation hour (generation.json
    wall time, model load included);
  - generated tokens per accepted test;
  - every status, and the error classes that dominate for small models,
    from rustc error codes: unknown symbol, wrong import, private item, type
    error, borrow error, other compile error; plus wrong assertion (the test
    fails on the real code).
A model is incomplete when a grade is missing, a grade is infra, or a
generation request failed. Incomplete models are listed, not ranked.

Reach: every accepted test carries how the evaluator proved it went through
the mutated function ("probe", or "const_fn_demoted_probe" for a mutant in a
const fn), counted per model. A not_checkable grade (a const fn mutant whose
probe build cannot compile) is never a kill: it counts as a sample that did
not kill, in the denominator like any other, and the board names the mutants
it happened on. The plan's pre-filter drops such mutants before a run, so it
should only appear when the test itself uses the fn in a const context.
"""
import argparse
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.board.assemble import _ok_file, plan_copies  # noqa: E402
from v3.board.stats import wilson  # noqa: E402
from v3.schema.candidate import is_id  # noqa: E402
from v3.schema.mutant_grade import STATUSES, GradeError, validate_grade  # noqa: E402

ERROR_CLASSES = {
    "unknown_symbol": {"E0412", "E0422", "E0423", "E0425", "E0433", "E0531", "E0532", "E0574", "E0599", "E0609",
                       "E0560", "E0559"},
    "wrong_import": {"E0432", "E0252", "E0254", "E0255", "E0659", "E0430", "E0431"},
    "private_item": {"E0603", "E0616", "E0624", "E0451"},
    "type_error": {"E0308", "E0277", "E0061", "E0369", "E0282", "E0283", "E0614", "E0600", "E0604", "E0605",
                   "E0606", "E0107", "E0053"},
    "borrow_error": {"E0382", "E0499", "E0502", "E0505", "E0506", "E0507", "E0596", "E0597", "E0716", "E0384",
                     "E0381", "E0515"},
}
CLASS_ORDER = ("unknown_symbol", "wrong_import", "private_item", "type_error", "borrow_error", "other_compile",
               "wrong_assertion")


def error_class(grade):
    """One class per graded failure, or None."""
    if grade["status"] == "fails_on_original":
        return "wrong_assertion"
    if grade["status"] not in ("compile_error", "mutant_build_error"):
        return None
    codes = set(grade.get("rustc_codes") or [])
    for name in CLASS_ORDER[:5]:
        if codes & ERROR_CLASSES[name]:
            return name
    return "other_compile"


def load_json_tree(base, depth):
    out = {}
    base = Path(base)
    if not base.is_dir():
        return out
    for path in sorted(base.rglob("*.json")):
        parts = path.relative_to(base).parts
        if len(parts) != depth or not all(is_id(p) for p in parts[:-1]):
            continue
        try:
            out[tuple(parts[:-1]) + (parts[-1][:-5],)] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
    return out


def _fmt_rate(x, n):
    lo, hi = wilson(x, n)
    pct = 100.0 * x / n if n else 0.0
    return f"{x}/{n} ({pct:.0f}%, {100 * lo:.0f} to {100 * hi:.0f})"


def build(grades_dir, cand_dir, gen_dir, expected, evaluation, run_id=None, sha=None):
    grades = load_json_tree(grades_dir, 3)
    cands = load_json_tree(cand_dir, 3)
    models, tasks, samples = expected["models"], expected["tasks"], expected["samples"]
    k_max = len(samples)
    board = {"schema": "v3-mutant-board-1", "run_id": run_id, "sha": sha, "models": {}, "incomplete": {},
             "tasks": tasks, "samples": samples, "not_checkable": {},
             "suite_excluded": suite_excluded_summary(evaluation),
             "target_commit": evaluation.get("target_commit"), "evaluator_hash": evaluation.get("evaluator_hash"),
             "evaluate_s": evaluation.get("evaluate_s"), "candidate_ms": evaluation.get("candidate_ms")}
    accepted_files = []
    for model in models:
        problems = []
        gen = {}
        gpath = Path(gen_dir) / model / "generation.json"
        if gpath.is_file():
            try:
                gen = json.loads(gpath.read_text())
            except ValueError:
                problems.append("generation.json unreadable")
        else:
            problems.append("no generation.json")
        status = Counter()
        classes = Counter()
        per_task = {}
        gen_tokens = 0
        accepted_tests = 0
        reach = Counter()
        for task in tasks:
            row = []
            for sid in samples:
                g = grades.get((model, task, sid))
                c = cands.get((model, task, sid)) or {}
                tok = (c.get("tokens") or {}).get("generated")
                if isinstance(tok, int) and not isinstance(tok, bool):
                    gen_tokens += tok
                if c.get("stop_reason") == "error":
                    problems.append(f"generation error: {task}/{sid}")
                if g is None:
                    problems.append(f"missing grade: {task}/{sid}")
                    row.append(None)
                    continue
                try:
                    validate_grade(g)
                except GradeError as exc:
                    problems.append(f"invalid grade {task}/{sid}: {exc}")
                    row.append(None)
                    continue
                st = g["status"]
                status[st] += 1
                if st == "infra":
                    problems.append(f"infra: {task}/{sid}: {(g.get('detail') or '')[:80]}")
                cls = error_class(g)
                if cls:
                    classes[cls] += 1
                ok = st == "accepted"
                row.append(ok)
                if st == "not_checkable":
                    board["not_checkable"].setdefault(task, []).append(f"{model}/{sid}")
                if ok:
                    reach[g.get("reach")] += 1
                    accepted_tests += 1
                    accepted_files.append(((model, task, sid), g["sources"]["extracted"]))
            per_task[task] = row
        pass_at = {}
        for k in range(1, k_max + 1):
            killed = sum(1 for row in per_task.values() if any(x is True for x in row[:k]))
            lo, hi = wilson(killed, len(tasks))
            pass_at[k] = {"killed": killed, "of": len(tasks), "low": round(lo, 4), "high": round(hi, 4)}
        killed_k = pass_at[k_max]["killed"] if k_max else 0
        wall = gen.get("wall_s")
        hours = wall / 3600.0 if isinstance(wall, (int, float)) and wall > 0 else None
        info = {
            "configuration": gen.get("configuration"), "arch": gen.get("arch"), "wall_s": wall,
            "statuses": dict(sorted(status.items())), "error_classes": {c: classes.get(c, 0) for c in CLASS_ORDER},
            "pass_at": pass_at, "accepted_tests": accepted_tests, "graded": sum(status.values()),
            "accepted_by_reach": dict(sorted(reach.items())),
            "generated_tokens": gen_tokens,
            "tokens_per_accepted_test": round(gen_tokens / accepted_tests) if accepted_tests else None,
            "killed_per_gen_hour": round(killed_k / hours, 2) if hours else None,
            "accepted_per_gen_hour": round(accepted_tests / hours, 2) if hours else None,
            "per_task": {t: [None if x is None else bool(x) for x in row] for t, row in per_task.items()},
        }
        board["models"][model] = info
        if problems:
            board["incomplete"][model] = sorted(set(problems))[:30]
    return board, accepted_files


def suite_excluded_summary(evaluation):
    """Per package: how many test targets were excluded at baseline, which, and which ones were kept."""
    base = ((evaluation or {}).get("prepare") or {}).get("baseline") or {}
    out = {}
    for pkg, b in sorted(base.items()):
        excluded = b.get("excluded") or []
        kept = b.get("kept") or []
        out[pkg] = {"excluded": len(excluded), "of": len(excluded) + len(kept),
                    "excluded_targets": [e.get("target") for e in excluded], "kept_targets": kept,
                    "failed_tests": {e.get("target"): len(e.get("failed") or []) for e in excluded}}
    return out


def render(board):
    k = len(board["samples"])
    out = [f"# Mutant killers: run {board.get('run_id') or 'local'}", ""]
    out.append(f"- target commit: `{board.get('target_commit')}`")
    out.append(f"- evaluator hash: `{(board.get('evaluator_hash') or '')[:16]}`")
    out.append(f"- mutants: {len(board['tasks'])}, samples per mutant: {k} (s0 is temperature 0)")
    ms = board.get("candidate_ms") or []
    if ms:
        out.append(f"- evaluator time per candidate: median {ms[len(ms) // 2] / 1000:.1f} s, "
                   f"max {ms[-1] / 1000:.1f} s; whole evaluation {board.get('evaluate_s')} s")
    out.append("")
    complete = [m for m in board["models"] if m not in board["incomplete"]]
    ranked = sorted(complete, key=lambda m: (-board["models"][m]["pass_at"][k]["killed"],
                                             -board["models"][m]["pass_at"][1]["killed"]))
    out.append("## Killed mutants (Wilson 95% interval)\n")
    out.append(f"| Model | pass@1 | pass@{k} | accepted tests | killed per gen hour | accepted per gen hour | "
               f"tokens per accepted test | arch |")
    out.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for m in ranked + [m for m in board["models"] if m not in complete]:
        info = board["models"][m]
        pa = info["pass_at"]
        mark = "" if m in complete else " (incomplete)"
        out.append(f"| {m}{mark} | {_fmt_rate(pa[1]['killed'], pa[1]['of'])} | "
                   f"{_fmt_rate(pa[k]['killed'], pa[k]['of'])} | {info['accepted_tests']}/{info['graded']} | "
                   f"{info['killed_per_gen_hour']} | {info['accepted_per_gen_hour']} | "
                   f"{info['tokens_per_accepted_test']} | {info['arch']} |")
    out.append("")
    out.append("## Statuses (all samples)\n")
    names = list(STATUSES)
    out.append("| Model | " + " | ".join(names) + " |")
    out.append("| --- |" + " --- |" * len(names))
    for m, info in board["models"].items():
        out.append(f"| {m} | " + " | ".join(str(info["statuses"].get(s, 0)) for s in names) + " |")
    out.append("")
    out.append("## Error classes (from rustc error codes; wrong assertion = fails on the real code)\n")
    out.append("| Model | " + " | ".join(CLASS_ORDER) + " |")
    out.append("| --- |" + " --- |" * len(CLASS_ORDER))
    for m, info in board["models"].items():
        out.append(f"| {m} | " + " | ".join(str(info["error_classes"][c]) for c in CLASS_ORDER) + " |")
    out.append("")
    out.append("## Mutant x model (accepted samples / samples)\n")
    models = list(board["models"])
    out.append("| Mutant | " + " | ".join(models) + " |")
    out.append("| --- |" + " --- |" * len(models))
    for t in board["tasks"]:
        cells = []
        for m in models:
            row = board["models"][m]["per_task"].get(t, [])
            cells.append(f"{sum(1 for x in row if x)}/{len(row)}")
        out.append(f"| {t} | " + " | ".join(cells) + " |")
    if board.get("suite_excluded"):
        out.append("\n## Test targets excluded at baseline (they fail on the unmodified code)\n")
        out.append("| Package | excluded / targets | excluded targets | kept targets |")
        out.append("| --- | --- | --- | --- |")
        for pkg, e in board["suite_excluded"].items():
            out.append(f"| {pkg} | {e['excluded']} / {e['of']} | {', '.join(e['excluded_targets']) or 'none'} | "
                       f"{', '.join(e['kept_targets']) or 'none'} |")
        out.append("\nAn excluded target is never run again for that package and never counts as a regression or a kill.")
    if board.get("not_checkable"):
        out.append("\n## Not checkable (counted as not killed)\n")
        out.append("Reach cannot be proven (the mutant is in a const fn and the probe build does not compile), "
                   "or every test target that covers the mutated file fails on the unmodified code. "
                   "Not a verdict on the test.\n")
        for t, who in sorted(board["not_checkable"].items()):
            out.append(f"- {t}: {len(who)} samples ({', '.join(who[:6])})")
    reach_rows = [(m, info.get("accepted_by_reach") or {}) for m, info in board["models"].items()]
    if any(r.get("const_fn_demoted_probe") for _, r in reach_rows):
        out.append("\n## Reach method of accepted tests\n")
        out.append("| Model | probe | const_fn_demoted_probe |")
        out.append("| --- | --- | --- |")
        for m, r in reach_rows:
            out.append(f"| {m} | {r.get('probe', 0)} | {r.get('const_fn_demoted_probe', 0)} |")
    if board["incomplete"]:
        out.append("\n## Incomplete models\n")
        for m, probs in board["incomplete"].items():
            out.append(f"- {m}: " + "; ".join(probs[:8]))
    out.append("\nAccepted tests are kept as files under accepted/. They were never pushed to the target project.")
    return "\n".join(out) + "\n"


def cmd_build(args):
    expected = json.loads(args.expected.read_text())
    evaluation = json.loads(args.evaluation.read_text()) if args.evaluation.is_file() else {}
    board, accepted = build(args.grades, args.candidates, args.gen, expected, evaluation, args.run_id, args.sha)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "board.json").write_text(json.dumps(board, indent=1, sort_keys=True) + "\n")
    (args.out / "board.md").write_text(render(board))
    for (model, task, sid), src in accepted:
        path = args.out / "accepted" / model / task / f"{sid}.rs.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(src, encoding="utf-8")
    print(json.dumps({"models": len(board["models"]), "accepted": len(accepted),
                      "incomplete": sorted(board["incomplete"])}))
    return 0


def cmd_assemble(args):
    copies, skipped = plan_copies(args.incoming, args.results)
    acc = args.results / "board" / "accepted"
    if acc.is_dir():
        for path in sorted(acc.rglob("*")):
            if path.is_dir() and not path.is_symlink():
                continue
            parts = path.relative_to(acc).parts
            good = (len(parts) == 3 and is_id(parts[0]) and is_id(parts[1]) and parts[2].endswith(".rs.txt")
                    and is_id(parts[2][:-7]) and _ok_file(path))
            rel = "accepted/" + "/".join(parts)
            (copies.append((path, rel)) if good else skipped.append(rel))
    for src, rel in copies:
        dst = args.dest / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    print(json.dumps({"copied": len(copies), "skipped": skipped[:50]}))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--grades", type=Path, required=True)
    b.add_argument("--candidates", type=Path, required=True)
    b.add_argument("--gen", type=Path, required=True)
    b.add_argument("--expected", type=Path, required=True)
    b.add_argument("--evaluation", type=Path, required=True)
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--run-id", default=None)
    b.add_argument("--sha", default=None)
    a = sub.add_parser("assemble")
    a.add_argument("--incoming", type=Path, required=True)
    a.add_argument("--results", type=Path, required=True)
    a.add_argument("--dest", type=Path, required=True)
    args = ap.parse_args(argv)
    return cmd_build(args) if args.cmd == "build" else cmd_assemble(args)


if __name__ == "__main__":
    sys.exit(main())
