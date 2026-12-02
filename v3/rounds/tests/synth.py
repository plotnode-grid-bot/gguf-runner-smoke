"""Synthetic grades, candidates and round folders for the rounds and sets tests."""
import hashlib
import json
from pathlib import Path

from v3.gen.generate import sample_plan
from v3.rounds import configs as C
from v3.schema.grade import SCHEMA, validate_grade

EV_HASH = "e" * 64
SENTINEL = "HIDDEN_SECRET_7f3a"


def h(text):
    return hashlib.sha256(text.encode()).hexdigest()


def grade(model, task, sid, status, *, errors=None, diagnostics=None, source="pub fn f() {}", fixed=None,
          public_failures=None, hidden=False, behaviour_hash=None, task_hash=None, total_ms=1500):
    """A valid grade record. hidden=True fills every hidden field with SENTINEL."""
    stages = [{"name": "validate", "ok": True}, {"name": "extract", "ok": True}, {"name": "scan", "ok": True},
              {"name": "materialize", "ok": True}]
    if status in ("compile_error",):
        stages.append({"name": "check", "ok": False, "errors": errors if errors is not None else 2,
                       "codes": ["E0308"]})
    else:
        stages.append({"name": "check", "ok": True, "errors": 0, "codes": []})
    if status == "signature_mismatch":
        stages.append({"name": "build_runner", "ok": False, "codes": ["E0061"]})
    if status in ("pass", "wrong_answer"):
        stages += [{"name": "build_runner", "ok": True}, {"name": "judge", "ok": True}]
        pub_ok = not (status == "wrong_answer" and public_failures)
        stages.append({"name": "run_public", "ok": pub_ok, "status": "pass" if pub_ok else "wrong_answer",
                       "result": {"cases_planned": 2, "cases_run": 2, "mismatches": 0 if pub_ok else 1},
                       "failures": public_failures or []})
        hid_fail = [{"index": 3, "input": SENTINEL, "got": SENTINEL, "want": SENTINEL}] if hidden else []
        stages.append({"name": "run_hidden", "ok": status == "pass", "status": status,
                       "result": {"cases_planned": 50, "cases_run": 50, "mismatches": 0 if status == "pass" else 4},
                       "failures": hid_fail})
    g = {
        "schema": SCHEMA,
        "candidate": {"model": model, "task": task, "sample_id": sid, "protocol": "v3-whole-fn-1",
                      "run_id": "1", "raw_sha256": h(f"{model}{task}{sid}")},
        "task_version": 1, "task_hash": task_hash or h(task), "evaluator_hash": EV_HASH,
        "status": status, "detail": None, "stages": stages,
        "sources": {"extracted": source, "fixed": fixed},
        "rustc_codes": ["E0308"] if status in ("compile_error", "signature_mismatch") else [],
        "diagnostics": diagnostics if status in ("compile_error", "signature_mismatch") else None,
        "behaviour_hash": behaviour_hash, "seed": 12345, "cases": 50, "timing": {"total_ms": total_ms},
    }
    if hidden:
        g["detail"] = f"hidden: {SENTINEL} 4 mismatches"
        g["behaviour_hash"] = h(SENTINEL)
        g["timing"]["note"] = SENTINEL
        g["hidden_inputs"] = [SENTINEL]
        g["candidate"]["run_id"] = SENTINEL[:20]
        for st in g["stages"]:
            st.setdefault("sandbox", {"stderr": SENTINEL})
            if st["name"] == "run_hidden":
                st["result"]["note"] = SENTINEL
    return validate_grade(g)


def candidate(model, task, sid, *, gen_tokens=100, prompt_tokens=300, wall_s=4.0, temperature=0.0):
    return {"model": model, "task": task, "sample_id": sid, "protocol": "v3-whole-fn-1",
            "raw_completion": "```rust\npub fn f() {}\n```", "stop_reason": "stop", "temperature": temperature,
            "seed": 1, "tokens": {"prompt": prompt_tokens, "generated": gen_tokens},
            "timings": {"wall_s": wall_s}, "llama_build": "b12904-abc", "gguf_sha256": "a" * 64,
            "cpu": "Neoverse-N2", "run_id": "1"}


def write(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1))


def config(cid):
    return C.resolved(C.load(cid))


def make_round(root, round_no, cid, tasks_in, results, *, skipped=None, picked_by="set", pick_probability=1.0,
               wall_s=600.0, grade_kw=None, name=None):
    """Write an r<N>-eval style folder. results: {task: [status per sample]}.

    grade_kw: {(task, sample_id): extra kwargs for grade()}.
    """
    cfg = config(cid)
    model = cfg["model"]
    d = Path(root) / (name or f"r{round_no}-eval")
    attempted = [t for t in tasks_in if t in results]
    samples = [s["sample_id"] for s in sample_plan(cfg["samples"])]
    solved = []
    per_request = []
    for task in attempted:
        for i, sid in enumerate(samples):
            status = results[task][i]
            kw = (grade_kw or {}).get((task, sid), {})
            write(d / "eval" / "grades" / model / task / f"{sid}.json", grade(model, task, sid, status, **kw))
            write(d / "incoming" / "candidates" / model / task / f"{sid}.json", candidate(model, task, sid))
            per_request.append({"task": task, "sample_id": sid})
            if status == "pass" and task not in solved:
                solved.append(task)
    write(d / "eval" / "expected.json", {"models": [model], "tasks": attempted, "samples": samples})
    write(d / "eval" / "evaluation.json", {"evaluator_hash": EV_HASH, "seed": 12345})
    write(d / "incoming" / "gen" / model / "generation.json", {
        "model": model, "arch": "aarch64", "wall_s": wall_s, "started_at": "2026-12-02T10:00:00Z",
        "protocol": cfg["protocol"], "n_predict": cfg["n_predict_resolved"], "config_id": cid,
        "settings": {"sampler": cfg["sampler_resolved"], "reasoning": cfg["reasoning_resolved"]},
        "per_request": per_request, "totals": {"generated_tokens": 100 * len(per_request)},
        "machine": {"cpu": "Neoverse-N2"}, "model_meta": {"gguf_sha256": "a" * 64}})
    rec = {"schema": "v3-round-1", "run_id": "1", "round": round_no, "config": cfg, "picked_by": picked_by,
           "pick_probability": pick_probability, "tasks_in": list(tasks_in), "attempted": attempted,
           "skipped": skipped or {}, "shards": [0], "solved": solved,
           "unsolved": [t for t in tasks_in if t not in solved], "status_counts": {}}
    write(d / "round.json", rec)
    return d
