#!/usr/bin/env python3
"""Build the results board from grades, candidates and the completeness report.

    python3 -m v3.board.build_board build --grades DIR --candidates DIR --gen DIR \
        --expected FILE --completeness FILE --evaluation FILE --out DIR \
        [--run-id ID] [--sha SHA] [--catalog v3/tasks/catalog.json] [--pins pins.json]
    python3 -m v3.board.build_board compare --grades DIR --expected FILE --a MODEL --b MODEL [--k K]

`build` writes board.json, board.md and manifest.json. Only models that
complete.py calls complete, and whose candidates hold no generation error,
are ranked. Every other model is listed under "incomplete" with its reasons.

The ranking is by pass@K (any of the K samples passes), then pass@1, then the
mean pass rate. For each pair of neighbours in the ranking an exact McNemar
test on per-task pass@K says whether the data separates them. When p > 0.05
the board says "not separable" instead of implying an order.

Everything read here is data. Candidate and generation files come from the
generation jobs and are only counted, never trusted for grades.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.board.stats import mcnemar_exact, wilson  # noqa: E402
from v3.schema.candidate import CandidateError, validate_candidate  # noqa: E402
from v3.schema.grade import GradeError, validate_grade  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "v3-board-1"
ALPHA = 0.05


# ---------------------------------------------------------------- loading

def _read_json(path, limit=5_000_000):
    try:
        path = Path(path)
        if not path.is_file() or path.stat().st_size > limit:
            return None
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def load_grades(grades_dir, cells):
    """{(model, task, sample): status} for valid grades of expected cells."""
    out = {}
    for model, task, sid in cells:
        obj = _read_json(Path(grades_dir) / model / task / f"{sid}.json")
        if obj is None:
            continue
        try:
            grade = validate_grade(obj)
        except GradeError:
            continue
        c = grade["candidate"]
        if (c["model"], c["task"], c["sample_id"]) == (model, task, sid):
            out[(model, task, sid)] = grade["status"]
    return out


def load_candidates(cand_dir, cells):
    """{cell: {"stop_reason", "generated", "temperature"}} for readable records."""
    out = {}
    for model, task, sid in cells:
        obj = _read_json(Path(cand_dir) / model / task / f"{sid}.json")
        if obj is None:
            continue
        try:
            rec = validate_candidate(obj)
        except CandidateError:
            continue
        if (rec["model"], rec["task"], rec["sample_id"]) != (model, task, sid):
            continue
        out[(model, task, sid)] = {"stop_reason": rec["stop_reason"],
                                   "generated": (rec.get("tokens") or {}).get("generated"),
                                   "temperature": rec.get("temperature")}
    return out


def _clean(text, limit=120):
    if not isinstance(text, str):
        return None
    text = re.sub(r"[\x00-\x1f|`<>]", " ", text).strip()
    return text[:limit] or None


def load_generation(gen_dir, model):
    obj = _read_json(Path(gen_dir) / model / "generation.json") or {}
    meta = obj.get("model_meta") if isinstance(obj.get("model_meta"), dict) else {}
    machine = obj.get("machine") if isinstance(obj.get("machine"), dict) else {}
    server = obj.get("server") if isinstance(obj.get("server"), dict) else {}
    build = server.get("build") if isinstance(server.get("build"), dict) else {}
    wall = obj.get("wall_s")
    sha = meta.get("gguf_sha256")
    arch = obj.get("arch") if isinstance(obj.get("arch"), str) else machine.get("arch")
    return {
        "present": bool(obj),
        "arch": _clean(arch, 20),
        "configuration": _clean(obj.get("configuration"), 160),
        "wall_s": wall if isinstance(wall, (int, float)) and not isinstance(wall, bool) and wall > 0 else None,
        "gguf_sha256": sha if isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{64}", sha) else None,
        "cpu": _clean(machine.get("cpu")),
        "llama_build": _clean("b{}-{}".format(build.get("build"), build.get("commit")) if build.get("build") else None),
        "server_error": _clean(obj.get("server_error"), 300),
        # Set by `v3.gen.shards fold` for a model split over several jobs.
        "shards_missing": [i for i in obj.get("shards_missing") or [] if isinstance(i, int)]
        if isinstance(obj.get("shards_missing"), list) else [],
        "shard_count": obj.get("shard_count") if isinstance(obj.get("shard_count"), int) else None,
    }


# ---------------------------------------------------------------- metrics

def rate(x, n):
    lo, hi = wilson(x, n)
    return {"x": x, "n": n, "rate": (x / n) if n else None, "low": round(lo, 4), "high": round(hi, 4)}


def pass_table(grades, model, tasks, samples):
    """{task: [bool per sample]}"""
    return {t: [grades.get((model, t, s)) == "pass" for s in samples] for t in tasks}


def solved_at(table, k):
    """{task: bool}: any of the first k samples passes."""
    return {t: any(row[:k]) for t, row in table.items()}


def paired_compare(a_solved, b_solved):
    """Exact McNemar on two {task: bool} maps over their shared tasks."""
    tasks = sorted(set(a_solved) & set(b_solved))
    both = sum(1 for t in tasks if a_solved[t] and b_solved[t])
    a_only = sum(1 for t in tasks if a_solved[t] and not b_solved[t])
    b_only = sum(1 for t in tasks if b_solved[t] and not a_solved[t])
    p = mcnemar_exact(a_only, b_only)
    return {"n_tasks": len(tasks), "both": both, "a_only": a_only, "b_only": b_only,
            "neither": len(tasks) - both - a_only - b_only, "p_value": round(p, 6), "separable": p <= ALPHA}


def model_metrics(grades, cands, gen, model, tasks, samples):
    k_max = len(samples)
    table = pass_table(grades, model, tasks, samples)
    n_tasks = len(tasks)
    statuses = Counter(grades.get((model, t, s), "missing") for t in tasks for s in samples)
    passes = statuses.get("pass", 0)
    total = n_tasks * k_max
    pass_at = {str(k): rate(sum(solved_at(table, k).values()), n_tasks) for k in range(1, k_max + 1)}
    greedy = [s for s in samples if (cands.get((model, tasks[0], s)) or {}).get("temperature") == 0] if tasks else []
    g_index = samples.index(greedy[0]) if greedy else 0
    pass1 = rate(sum(1 for t in tasks if table[t][g_index]), n_tasks)
    cand_cells = [cands.get((model, t, s)) for t in tasks for s in samples]
    stop = Counter(c["stop_reason"] for c in cand_cells if c)
    capped = stop.get("length", 0)
    gen_tokens = sum(c["generated"] for c in cand_cells if c and isinstance(c.get("generated"), int))
    solved = sum(solved_at(table, k_max).values())
    hours = gen["wall_s"] / 3600 if gen.get("wall_s") else None
    return {
        "pass_at_1": dict(pass1, sample=samples[g_index]),
        "mean_pass_rate": rate(passes, total),
        "pass_at_k": pass_at,
        "solved_tasks": solved,
        "solved_per_gen_hour": round(solved / hours, 3) if hours else None,
        "gen_tokens_per_solved": round(gen_tokens / solved, 1) if solved else None,
        "generated_tokens": gen_tokens,
        "generation_hours": round(hours, 4) if hours else None,
        "gen_tokens_per_second": round(gen_tokens / gen["wall_s"], 2) if gen.get("wall_s") else None,
        "configuration": gen.get("configuration") or model,
        "status_counts": dict(sorted(statuses.items())),
        "stop_reasons": dict(sorted(stop.items())),
        "token_cap_share": rate(capped, sum(stop.values())) if stop else None,
    }, table


def greedy_order(solved_sets, tie_key):
    """Pick the model that adds the most new tasks, again and again."""
    left = set(solved_sets)
    covered = set()
    order = []
    while left:
        best = max(sorted(left), key=lambda m: (len(solved_sets[m] - covered), tie_key(m)))
        new = sorted(solved_sets[best] - covered)
        order.append({"model": best, "adds": len(new), "new_tasks": new, "covered_after": len(covered) + len(new)})
        covered |= set(new)
        left.remove(best)
    return order


# ---------------------------------------------------------------- board

def build(expected, completeness, evaluation, grades_dir, cand_dir, gen_dir, run_id=None, sha=None,
          catalog=None, pins=None, tasks_dir=None):
    models = list(expected["models"])
    tasks = list(expected["tasks"])
    samples = list(expected["samples"])
    cells = [(m, t, s) for m in models for t in tasks for s in samples]
    grades = load_grades(grades_dir, cells)
    cands = load_candidates(cand_dir, cells)
    gens = {m: load_generation(gen_dir, m) for m in models}
    k_max = len(samples)

    complete_set = set((completeness or {}).get("complete_models") or [])
    reasons = {m: list(v) for m, v in ((completeness or {}).get("incomplete_models") or {}).items()}
    if not completeness:
        for m in models:
            reasons.setdefault(m, []).append("no completeness report")
    for err in (completeness or {}).get("errors") or []:
        for m in models:
            reasons.setdefault(m, []).append(f"global: {err}")
    for m in models:
        errs = [c for c in cells if c[0] == m and (cands.get(c) or {}).get("stop_reason") == "error"]
        if errs:
            reasons.setdefault(m, []).append(f"{len(errs)} generation errors (stop_reason error), e.g. {'/'.join(errs[0][1:])}")
        if gens[m]["shards_missing"]:
            reasons.setdefault(m, []).append(
                f"generation shards missing: {', '.join(map(str, gens[m]['shards_missing']))} of {gens[m]['shard_count']}")
        if m not in complete_set:
            reasons.setdefault(m, [])
    complete = [m for m in models if m in complete_set and not reasons.get(m)]
    incomplete = {m: (reasons.get(m) or ["not listed as complete"])[:20] for m in models if m not in complete}

    per_model, tables = {}, {}
    for m in complete:
        per_model[m], tables[m] = model_metrics(grades, cands, gens[m], m, tasks, samples)
    solved = {m: {t for t, ok in solved_at(tables[m], k_max).items() if ok} for m in complete}

    def rank_key(m):
        pm = per_model[m]
        return (pm["pass_at_k"][str(k_max)]["x"], pm["pass_at_1"]["x"], pm["mean_pass_rate"]["x"])

    ranking = sorted(complete, key=lambda m: (tuple(-v for v in rank_key(m)), m))
    rank_rows = []
    for i, m in enumerate(ranking):
        row = {"position": i + 1, "model": m}
        if i + 1 < len(ranking):
            nxt = ranking[i + 1]
            cmp = paired_compare(solved_at(tables[m], k_max), solved_at(tables[nxt], k_max))
            row["vs_next"] = dict(cmp, next=nxt, verdict="separable" if cmp["separable"] else "not separable")
        rank_rows.append(row)

    adds = {a: {b: sorted(solved[a] - solved[b]) for b in complete if b != a} for a in complete}
    matrix = {m: {t: {"passed": sum(tables[m][t]), "run": sum(1 for s in samples if (m, t, s) in grades)}
                  for t in tasks} for m in complete}
    partial = {m: dict(sorted(Counter(grades.get((m, t, s), "missing") for t in tasks for s in samples).items()))
               for m in incomplete}

    cat = catalog or {}
    ev = evaluation or {}
    suite = _suite(cat, tasks_dir)
    header = {
        "run_id": run_id,
        "sha": sha,
        "suite_hash": suite["suite_hash"],
        "catalog_check": suite["check"],
        "evaluator_hash": ev.get("evaluator_hash") or (completeness or {}).get("evaluator_hash"),
        "hidden_seed": ev.get("seed"),
        "cases": ev.get("cases"),
        "llama_build": sorted({g["llama_build"] for g in gens.values() if g["llama_build"]})
                       or ([(pins or {}).get("llama_cpp", {}).get("release")] if pins else []),
        "models": {m: {"gguf_sha256": gens[m]["gguf_sha256"], "cpu": gens[m]["cpu"], "arch": gens[m]["arch"],
                       "configuration": gens[m]["configuration"],
                       "generation_hours": round(gens[m]["wall_s"] / 3600, 4) if gens[m]["wall_s"] else None}
                   for m in models},
        "tasks": tasks,
        "samples": samples,
    }
    return {
        "schema": SCHEMA,
        "header": header,
        "ranking_rule": f"pass@{k_max}, then pass@1, then mean pass rate; neighbours compared with exact McNemar on per-task pass@{k_max}, alpha {ALPHA}",
        "ranking": rank_rows,
        "models": per_model,
        "matrix": matrix,
        "adds": adds,
        "greedy": greedy_order(solved, lambda m: rank_key(m)) if complete else [],
        "incomplete": {m: {"reasons": incomplete[m], "status_counts": partial[m]} for m in incomplete},
    }


def _suite(cat, tasks_dir):
    """Suite hash of the tasks dir the evaluator used, checked against catalog.json."""
    if tasks_dir is None:
        return {"suite_hash": cat.get("suite_hash"), "check": "not checked"}
    from v3.taskkit.build_catalog import build as build_catalog
    fresh = build_catalog(Path(tasks_dir))["suite_hash"]
    if not cat.get("suite_hash"):
        return {"suite_hash": fresh, "check": "no catalog.json"}
    return {"suite_hash": fresh, "check": "matches catalog.json" if cat["suite_hash"] == fresh
            else "differs from catalog.json"}


# ---------------------------------------------------------------- markdown

def _pct(r):
    if not r or r.get("rate") is None:
        return "n/a"
    return f"{100 * r['rate']:.0f}% ({r['x']}/{r['n']}, {100 * r['low']:.0f}-{100 * r['high']:.0f})"


def _na(value):
    return "n/a" if value is None else value


def render_md(board):
    h = board["header"]
    samples = h["samples"]
    k_max = len(samples)
    out = [f"# v3 board, run {h['run_id'] or 'local'}", ""]
    out += [
        f"- sha: `{h['sha']}`",
        f"- suite hash: `{h['suite_hash']}` ({h['catalog_check']})",
        f"- evaluator hash: `{h['evaluator_hash']}`",
        f"- hidden seed: `{h['hidden_seed']}`",
        f"- llama.cpp: {', '.join(str(b) for b in h['llama_build']) or 'unknown'}",
        f"- {len(h['tasks'])} tasks x {k_max} samples. Sample {samples[0]} is temperature 0; the rest are temperature 0.7.",
        "",
        "Rates show the share, the count, and the Wilson 95% interval in brackets.",
        "",
        "## Ranking",
        "",
        board["ranking_rule"] + ".",
        "",
        f"| # | model | configuration | pass@{k_max} | pass@1 (temp 0) | mean pass rate | vs next |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in board["ranking"]:
        pm = board["models"][row["model"]]
        vs = row.get("vs_next")
        vs_txt = f"{vs['verdict']} from {vs['next']} (p={vs['p_value']:.3g})" if vs else ""
        out.append(f"| {row['position']} | {row['model']} | {_na(pm.get('configuration'))} | "
                   f"{_pct(pm['pass_at_k'][str(k_max)])} | "
                   f"{_pct(pm['pass_at_1'])} | {_pct(pm['mean_pass_rate'])} | {vs_txt} |")
    if not board["ranking"]:
        out.append("| | no complete model | | | | | |")

    out += ["", "## pass@k", "", "| model | " + " | ".join(f"pass@{k}" for k in range(1, k_max + 1)) + " |",
            "| --- |" + " --- |" * k_max]
    for row in board["ranking"]:
        pm = board["models"][row["model"]]
        out.append(f"| {row['model']} | " + " | ".join(_pct(pm["pass_at_k"][str(k)]) for k in range(1, k_max + 1)) + " |")

    out += ["", "## Cost and stops", "",
            "| model | solved tasks | solved per generation hour | generated tokens per solved task | generated tokens per second | hit token cap | statuses |",
            "| --- | --- | --- | --- | --- | --- | --- |"]
    for row in board["ranking"]:
        pm = board["models"][row["model"]]
        st = ", ".join(f"{k} {v}" for k, v in pm["status_counts"].items())
        out.append(f"| {row['model']} | {pm['solved_tasks']} | {_na(pm['solved_per_gen_hour'])} | "
                   f"{_na(pm['gen_tokens_per_solved'])} | {_na(pm['gen_tokens_per_second'])} | "
                   f"{_pct(pm['token_cap_share'])} | {st} |")

    ranked = [r["model"] for r in board["ranking"]]
    if ranked:
        out += ["", "## Columns", "", "Each column below is one configuration (model, protocol, request path, sampler for samples 1 and up):", ""]
        for i, m in enumerate(ranked, 1):
            out.append(f"{i}. {m}: {_na(h['models'][m].get('configuration'))}")
        out += ["", "## Model x task (samples passed / samples run)", "",
                "| task | " + " | ".join(ranked) + " |", "| --- |" + " --- |" * len(ranked)]
        for t in h["tasks"]:
            out.append(f"| {t} | " + " | ".join(
                f"{board['matrix'][m][t]['passed']}/{board['matrix'][m][t]['run']}" for m in ranked) + " |")

        out += ["", f"## What each model adds (tasks solved at pass@{k_max} by the row model and not by the column model)", "",
                "| row adds over column | " + " | ".join(ranked) + " |", "| --- |" + " --- |" * len(ranked)]
        for a in ranked:
            out.append(f"| {a} | " + " | ".join("-" if a == b else str(len(board["adds"][a][b])) for b in ranked) + " |")
        out += ["", "Greedy order (each step takes the model that solves the most tasks not yet solved):", ""]
        for i, g in enumerate(board["greedy"], 1):
            new = ", ".join(g["new_tasks"]) if g["new_tasks"] else "nothing new"
            out.append(f"{i}. {g['model']}: +{g['adds']} ({new}); {g['covered_after']} covered")

    out += ["", "## Incomplete models (not ranked)", ""]
    if not board["incomplete"]:
        out.append("None.")
    for m, info in board["incomplete"].items():
        st = ", ".join(f"{k} {v}" for k, v in info["status_counts"].items())
        out.append(f"- **{m}** ({st})")
        for r in info["reasons"][:8]:
            out.append(f"  - {_clean(r, 300)}")

    out += ["", "## Models", "", "| model | gguf sha256 | architecture | CPU | generation hours |",
            "| --- | --- | --- | --- | --- |"]
    for m, info in h["models"].items():
        out.append(f"| {m} | `{_na(info['gguf_sha256'])}` | {_na(info.get('arch'))} | {_na(info['cpu'])} | "
                   f"{_na(info['generation_hours'])} |")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--grades", required=True, type=Path)
    b.add_argument("--candidates", required=True, type=Path)
    b.add_argument("--gen", required=True, type=Path)
    b.add_argument("--expected", required=True, type=Path)
    b.add_argument("--completeness", required=True, type=Path)
    b.add_argument("--evaluation", required=True, type=Path)
    b.add_argument("--out", required=True, type=Path)
    b.add_argument("--run-id", default=None)
    b.add_argument("--sha", default=None)
    b.add_argument("--inputs", default=None, help="JSON object of workflow inputs, kept in manifest.json")
    b.add_argument("--catalog", type=Path, default=ROOT / "v3" / "tasks" / "catalog.json")
    b.add_argument("--pins", type=Path, default=ROOT / "pins.json")
    b.add_argument("--tasks-dir", type=Path, default=ROOT / "v3" / "tasks")
    c = sub.add_parser("compare", help="exact McNemar on per-task pass@k for two models")
    c.add_argument("--grades", required=True, type=Path)
    c.add_argument("--expected", required=True, type=Path)
    c.add_argument("--a", required=True)
    c.add_argument("--b", required=True)
    c.add_argument("--k", type=int, default=None, help="default: all samples")
    args = ap.parse_args(argv)

    expected = json.loads(args.expected.read_text())
    if args.cmd == "compare":
        samples = expected["samples"]
        k = args.k or len(samples)
        if not 1 <= k <= len(samples):
            ap.error(f"k must be 1..{len(samples)}")
        cells = [(m, t, s) for m in (args.a, args.b) for t in expected["tasks"] for s in samples]
        grades = load_grades(args.grades, cells)
        res = paired_compare(solved_at(pass_table(grades, args.a, expected["tasks"], samples), k),
                             solved_at(pass_table(grades, args.b, expected["tasks"], samples), k))
        print(json.dumps(dict(res, a=args.a, b=args.b, k=k), indent=1))
        return 0

    board = build(expected, _read_json(args.completeness), _read_json(args.evaluation), args.grades,
                  args.candidates, args.gen, args.run_id, args.sha, _read_json(args.catalog), _read_json(args.pins),
                  args.tasks_dir)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "board.json").write_text(json.dumps(board, indent=1, sort_keys=True) + "\n")
    (args.out / "board.md").write_text(render_md(board))
    manifest = {
        "schema": "v3-manifest-1",
        "header": board["header"],
        "inputs": json.loads(args.inputs) if args.inputs else None,
        "expected": expected,
        "complete_models": [r["model"] for r in board["ranking"]],
        "incomplete_models": sorted(board["incomplete"]),
    }
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"ranked": len(board["ranking"]), "incomplete": len(board["incomplete"])}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
