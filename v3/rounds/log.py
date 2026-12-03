#!/usr/bin/env python3
"""The outcome log: one JSON line per attempt.

    python3 -m v3.rounds.log rounds --rounds DIR --run-id ID [--out FILE]
    python3 -m v3.rounds.log backfill --run-dir results/v3/<run> [--out FILE]

Every attempt is graded by a deterministic filter, so every attempt is an
exact label. The publish job of v3-set-run.yml writes the rows of a run to
results/v3/log/attempts-<run_id>.jsonl. `backfill` turns a published
v3-run.yml folder into rows (picked_by "benchmark", pick probability 1,
round 1). task_subfamily is recorded beside task_family because the two carry different
grain: suite 2 has 3 families and 31 subfamilies. Set building groups by the
family in the catalog at build time, not by the label in the row (usable_rows
overwrites it), so these two are the historical record of what a task was
called when the attempt was made. Keeping the finer one is what makes a
per-subfamily set possible later without re-reading every catalog version.

Rows never hold source code, prompts or hidden test data. They do hold how an
attempt failed (rustc codes, the first differing case number, how many cases
failed), which is a label, not test material: see fail_shape.

Row fields (schema v3-attempt-1): see FIELDS below and v3/README.md.
"""
import argparse
import json
import sys
import time
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.gen import registry as R  # noqa: E402
from v3.rounds import configs as C  # noqa: E402
from v3.rounds.common import TASK_TYPE, find_rounds, load_catalog, read_json, sample_index  # noqa: E402
from v3.rounds.merge import load_grade, round_attempts, tokens_of  # noqa: E402
from v3.schema.candidate import CandidateError, is_id, validate_candidate  # noqa: E402

SCHEMA = "v3-attempt-1"
FIELDS = ("schema", "attempt_id", "timestamp", "run_id", "round", "task_id", "task_type", "task_family",
          "task_hash", "config_id", "kind", "samples_k", "model", "model_sha256", "protocol", "sampler",
          "temperature", "reasoning", "sample_index", "picked_by", "pick_probability", "status", "accepted",
          "reject_stage", "tokens_in", "tokens_out", "gen_seconds", "runner_seconds_share", "eval_seconds",
          "runner_arch", "cpu", "llama_build", "evaluator_hash", "suite_hash", "behaviour_hash",
          "rustc_codes", "first_fail_index", "fail_cases", "task_subfamily")
ARCH = {"aarch64": "arm64", "arm64": "arm64", "x86_64": "x64", "amd64": "x64", "x64": "x64"}


def reject_stage(grade):
    """Where an attempt was stopped, or None for an accepted one."""
    if grade is None:
        return "missing"
    status = grade["status"]
    if status == "pass":
        return None
    fixed = {"compile_error": "compile", "signature_mismatch": "build_runner", "banned_construct": "scan",
             "extraction_failed": "extract", "truncated": "extract"}
    if status in fixed:
        return fixed[status]
    if status == "wrong_answer":
        pub = [s for s in grade["stages"] if s["name"] == "run_public"]
        return "run_public" if pub and not pub[0]["ok"] else "run_hidden"
    failed = [s["name"] for s in grade["stages"] if not s["ok"]]
    return failed[-1] if failed else (grade["stages"][-1]["name"] if grade["stages"] else status)


def fail_shape(grade):
    """How an attempt failed, not just that it did.

    reject_stage says where it stopped; these three say what it did there, so a
    later analysis can group by failure mode instead of by stage:

      rustc_codes       every rustc code the build saw (E0308, E0502, ...). The
                        evaluator accumulates these from the first check onwards,
                        so an accepted or wrong_answer attempt can carry codes the
                        compiler's one autofix round repaired. That is the point:
                        "compiled first time" and "was repaired into something that
                        runs" are different behaviours and should not look alike.
      first_fail_index  the judge's case index of the first failing case, public or
                        hidden. The number only; never the input or the answer.
      fail_cases        how many cases differed, panicked or had no output. 0 means
                        it ran and nothing failed; None means it never ran.

    All three come from the grade record the judge wrote. Nothing here reads a
    hidden input or an expected answer: the judge already dropped those from the
    hidden-mode failures, and only the case number is taken from either mode.
    """
    if not grade:
        return None, None, None
    codes = grade.get("rustc_codes")
    codes = sorted(c for c in codes if isinstance(c, str)) if isinstance(codes, list) else None
    index, cases, ran = None, 0, False
    for stage in grade.get("stages") or []:
        if not isinstance(stage, dict) or stage.get("name") not in ("run_public", "run_hidden"):
            continue
        ran = True
        counts = stage.get("result") if isinstance(stage.get("result"), dict) else {}
        cases += int(sum(_num(counts.get(k)) or 0 for k in ("mismatches", "panics", "missing")))
        if index is None:
            for f in stage.get("failures") or []:
                if isinstance(f, dict) and isinstance(f.get("index"), int):
                    index = f["index"]
                    break
    # 0 means it ran and nothing failed; None means it never got as far as running.
    return (codes or None), index, (cases if ran else None)


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def gen_facts(gen):
    """Facts from one generation.json (already parsed), used for every row of that model."""
    gen = gen if isinstance(gen, dict) else {}
    settings = gen.get("settings") if isinstance(gen.get("settings"), dict) else {}
    sampler = settings.get("sampler") if isinstance(settings.get("sampler"), dict) else None
    reasoning = settings.get("reasoning") if isinstance(settings.get("reasoning"), dict) else {}
    machine = gen.get("machine") if isinstance(gen.get("machine"), dict) else {}
    meta = gen.get("model_meta") if isinstance(gen.get("model_meta"), dict) else {}
    requests = len(gen.get("per_request") or []) or None
    wall = _num(gen.get("wall_s"))
    arch = gen.get("arch") if isinstance(gen.get("arch"), str) else machine.get("arch")
    try:
        label = R.sampler_label(sampler) if sampler else None
    except (KeyError, ValueError):
        label = None
    return {"sampler": label, "sampler_obj": sampler,
            "reasoning": reasoning.get("mode") + (f":{reasoning['value']}" if reasoning.get("value") else "")
            if isinstance(reasoning.get("mode"), str) else None,
            "runner_arch": ARCH.get(arch, arch if isinstance(arch, str) else None),
            "runner_seconds_share": round(wall / requests, 3) if wall and requests else None,
            "started_at": gen.get("started_at") if isinstance(gen.get("started_at"), str) else None,
            "model_sha256": meta.get("gguf_sha256") if isinstance(meta.get("gguf_sha256"), str) else None,
            "n_predict": _num(gen.get("n_predict")), "protocol": gen.get("protocol"),
            "config_id": gen.get("config_id") if is_id(gen.get("config_id")) else None}


def make_row(*, run_id, round_no, task, sid, grade, cand, cand_extra, cfg_id, kind, samples_k, model, protocol,
             picked_by, pick_probability, facts, catalog, registry_sha=None):
    cat = catalog["tasks"].get(task) or {}
    p_in, p_out = tokens_of(cand)
    timings = (cand or {}).get("timings") or {}
    g = grade or {}
    accepted = bool(grade) and grade["status"] == "pass"
    rustc_codes, first_fail_index, fail_cases = fail_shape(grade)
    total_ms = _num((g.get("timing") or {}).get("total_ms"))
    row = {
        "schema": SCHEMA,
        "attempt_id": f"{run_id}:r{round_no}:{cfg_id}:{task}:{sid}",
        "timestamp": facts.get("started_at") or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "run_id": str(run_id), "round": round_no, "task_id": task, "task_type": TASK_TYPE,
        "task_family": cat.get("family"), "task_subfamily": cat.get("subfamily"),
        "task_hash": g.get("task_hash") or cat.get("eval_task_hash"),
        "config_id": cfg_id, "kind": kind, "samples_k": samples_k, "model": model,
        "model_sha256": (cand or {}).get("gguf_sha256") or facts.get("model_sha256") or registry_sha,
        "protocol": protocol, "sampler": facts.get("sampler"), "temperature": _num((cand or {}).get("temperature")),
        "reasoning": facts.get("reasoning"), "sample_index": sample_index(sid),
        "picked_by": picked_by, "pick_probability": pick_probability,
        "status": grade["status"] if grade else "missing", "accepted": accepted,
        "reject_stage": reject_stage(grade), "tokens_in": p_in, "tokens_out": p_out,
        "gen_seconds": _num(timings.get("wall_s")), "runner_seconds_share": facts.get("runner_seconds_share"),
        "eval_seconds": round(total_ms / 1000, 3) if total_ms is not None else None,
        "runner_arch": facts.get("runner_arch"), "cpu": (cand or {}).get("cpu"),
        "llama_build": (cand or {}).get("llama_build"), "evaluator_hash": g.get("evaluator_hash"),
        "suite_hash": catalog.get("suite_hash"), "behaviour_hash": g.get("behaviour_hash"),
        "rustc_codes": rustc_codes, "first_fail_index": first_fail_index, "fail_cases": fail_cases,
    }
    return {k: row[k] for k in FIELDS}


def _registry_sha(model):
    try:
        return (R.load()["models"].get(model) or {}).get("sha256")
    except (OSError, ValueError):
        return None


def rows_for_rounds(rounds_root, run_id, catalog=None):
    catalog = catalog or load_catalog()
    rows = []
    for r, d in find_rounds(rounds_root).items():
        meta, atts = round_attempts(d)
        cfg = meta["config"]
        facts = gen_facts(read_json(d / "incoming" / "gen" / cfg["model"] / "generation.json"))
        reg_sha = _registry_sha(cfg["model"])
        for a in atts:
            rows.append(make_row(run_id=run_id, round_no=r, task=a["task"], sid=a["sample_id"], grade=a["grade"],
                                 cand=a["cand"], cand_extra=a["cand_extra"], cfg_id=cfg["id"], kind=cfg["kind"],
                                 samples_k=cfg["samples"], model=cfg["model"], protocol=cfg["protocol"],
                                 picked_by=meta.get("picked_by", "set"),
                                 pick_probability=meta.get("pick_probability", 1.0),
                                 facts=facts, catalog=catalog, registry_sha=reg_sha))
    return rows


def match_config(model, protocol, k, facts, library, reg):
    """The library configuration a v3-run model column matches, or an ad hoc id."""
    for cid, cfg in sorted(library.items()):
        if cfg["model"] != model or cfg["kind"] != "fresh" or cfg["protocol"] != protocol or cfg["samples"] != k:
            continue
        res = C.resolved(cfg, reg)
        if facts["sampler_obj"] is not None and facts["sampler_obj"] != res["sampler_resolved"]:
            continue
        if facts["n_predict"] is not None and facts["n_predict"] != res["n_predict_resolved"]:
            continue
        if facts["runner_arch"] is not None and facts["runner_arch"] != cfg["runner"]:
            continue
        return cid, "fresh"
    return f"adhoc.{model}.{protocol}.k{k}", "fresh"


def backfill(run_dir, catalog=None, library=None, reg=None):
    """Rows for a results/v3/<run>/ folder written by v3-run.yml."""
    run_dir = Path(run_dir)
    catalog = catalog or load_catalog()
    reg = reg or R.load()
    library = C.load_all(reg=reg) if library is None else library
    expected = read_json(run_dir / "expected.json") or {}
    manifest = read_json(run_dir / "manifest.json") or {}
    run_id = str((manifest.get("header") or {}).get("run_id") or run_dir.name)
    if not is_id(run_id):
        run_id = run_dir.name
    samples = list(expected.get("samples") or [])
    rows = []
    for model in expected.get("models") or []:
        if not is_id(model):
            continue
        gen = read_json(run_dir / "gen" / model / "generation.json")
        facts = gen_facts(gen)
        protocol = facts["protocol"] or ((manifest.get("inputs") or {}).get("protocol")) or "v3-whole-fn-1"
        cid, kind = match_config(model, protocol, len(samples), facts, library, reg)
        reg_sha = (reg["models"].get(model) or {}).get("sha256")
        for task in expected.get("tasks") or []:
            for sid in samples:
                grade = load_grade(run_dir / "grades" / model / task / f"{sid}.json")
                if grade is not None and (grade["candidate"]["task"], grade["candidate"]["sample_id"]) != (task, sid):
                    grade = None
                raw = read_json(run_dir / "candidates" / model / task / f"{sid}.json", 2_500_000)
                try:
                    cand = validate_candidate(raw) if raw is not None else None
                except CandidateError:
                    cand = None
                rows.append(make_row(run_id=run_id, round_no=1, task=task, sid=sid, grade=grade, cand=cand,
                                     cand_extra=raw or {}, cfg_id=cid, kind=kind, samples_k=len(samples),
                                     model=model, protocol=protocol, picked_by="benchmark", pick_probability=1.0,
                                     facts=facts, catalog=catalog, registry_sha=reg_sha))
    return run_id, rows


def write_rows(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n")


def read_rows(paths):
    """Rows from .jsonl files (or folders of them). Lines that are not rows are skipped."""
    out = []
    files = []
    for p in paths:
        p = Path(p)
        files += sorted(p.glob("*.jsonl")) if p.is_dir() else [p]
    for f in files:
        try:
            lines = f.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and row.get("schema") == SCHEMA:
                out.append(row)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rounds")
    r.add_argument("--rounds", required=True, type=Path)
    r.add_argument("--run-id", required=True)
    r.add_argument("--out", type=Path, default=None)
    b = sub.add_parser("backfill")
    b.add_argument("--run-dir", required=True, type=Path)
    b.add_argument("--out", type=Path, default=None, help="default results/v3/log/attempts-<run>.jsonl")
    args = ap.parse_args(argv)
    if args.cmd == "rounds":
        run_id, rows = args.run_id, rows_for_rounds(args.rounds, args.run_id)
    else:
        run_id, rows = backfill(args.run_dir)
    out = args.out or (C.ROOT / "results" / "v3" / "log" / f"attempts-{run_id}.jsonl")
    write_rows(out, rows)
    print(json.dumps({"rows": len(rows), "accepted": sum(r["accepted"] for r in rows), "out": str(out)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
