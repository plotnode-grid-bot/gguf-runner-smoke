"""Grade record: written only by the evaluator.

A grade record says what happened to one candidate. complete.py validates
every grade with validate_grade before anything is published.
"""
import re

from v3.schema.candidate import is_id

SCHEMA = "v3-grade-1"

# Exactly one of these. Order is the pipeline order.
STATUSES = {
    "pass": "The judge found every public and hidden case answered correctly, and the runner exited cleanly.",
    "wrong_answer": "It built and ran, but the judge found a case that differed from the reference or had no output (a crash or a limit kill).",
    "compile_error": "The candidate crate did not compile on its own, even after one compiler autofix.",
    "signature_mismatch": "The candidate compiled alone, but the runner could not call the entry function.",
    "banned_construct": "The source scan found a construct that could read files, env or escape the rules.",
    "extraction_failed": "No Rust source defining the entry function was found in the reply.",
    "truncated": "The reply hit the token limit inside an unclosed code block.",
    "timeout": "The runner hit its per-case limit or its wall clock limit, or a build hit its wall clock limit.",
    "infra": "Trusted code or the machine failed (bad record, judge build or run failed, docker error). Never caused by candidate code.",
}

HEX64 = re.compile(r"^[0-9a-f]{64}$")


class GradeError(ValueError):
    """The record does not have the grade shape."""


def _need(cond, msg):
    if not cond:
        raise GradeError(msg)


def validate_grade(obj) -> dict:
    """Raise GradeError when obj is not a well formed grade record."""
    _need(isinstance(obj, dict), "grade is not an object")
    _need(obj.get("schema") == SCHEMA, "wrong schema tag")
    cand = obj.get("candidate")
    _need(isinstance(cand, dict), "candidate missing")
    for key in ("model", "task", "sample_id"):
        _need(is_id(cand.get(key)), f"bad candidate.{key}")
    _need(isinstance(cand.get("raw_sha256"), str) and HEX64.match(cand["raw_sha256"]), "bad raw_sha256")
    _need(obj.get("status") in STATUSES, "bad status")
    _need(isinstance(obj.get("task_version"), int) or obj.get("task_version") is None, "bad task_version")
    for key in ("task_hash", "evaluator_hash"):
        _need(isinstance(obj.get(key), str) and HEX64.match(obj[key]), f"bad {key}")
    _need(isinstance(obj.get("stages"), list), "stages missing")
    for stage in obj["stages"]:
        _need(isinstance(stage, dict) and isinstance(stage.get("name"), str), "bad stage")
        _need(isinstance(stage.get("ok"), bool), "stage without ok")
    sources = obj.get("sources")
    _need(isinstance(sources, dict), "sources missing")
    for key in ("extracted", "fixed"):
        _need(sources.get(key) is None or isinstance(sources.get(key), str), f"bad sources.{key}")
    _need(isinstance(obj.get("timing"), dict), "timing missing")
    _need(isinstance(obj.get("seed"), int) and isinstance(obj.get("cases"), int), "seed/cases missing")
    if obj["status"] == "pass":
        ok = {s["name"]: s["ok"] for s in obj["stages"]}
        for name in ("validate", "extract", "scan", "build_runner", "judge", "run_public", "run_hidden"):
            _need(ok.get(name) is True, f"pass without a passed {name} stage")
        _need(not obj.get("scan_bypassed"), "pass with scan bypassed")
    return obj
