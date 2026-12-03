"""Grade record for the mutant-killer job: written only by v3/realwork/evaluate_mutant.py.

Same shape as the benchmark grade (v3/schema/grade.py), with this job's
statuses and stages, a task block instead of seed and cases, and the target
commit the test was checked against.
"""
import re

from v3.schema.candidate import is_id

SCHEMA = "v3-mutant-grade-2"

# Exactly one of these. Order is the pipeline order.
STATUSES = {
    "accepted": "Passed on the real code every time, failed on the mutant inside the mutated function (reach proven by a probe), and the crate's suite stayed green with it.",
    "infra": "Trusted code, the target tree or the machine failed (bad record, stale task, baseline suite red, docker error). Never caused by the test.",
    "extraction_failed": "No rust code block with a #[test] fn was found in the reply.",
    "truncated": "The reply hit the token limit inside an unclosed code block.",
    "banned_construct": "The scan rejected the test: a banned name, more than one fn, a `mod`, a `use` outside the allow-list, or it never names the mutated function.",
    "compile_error": "The test did not compile against the real code.",
    "timeout": "A build, or the test on the real code, hit its wall clock limit.",
    "fails_on_original": "The test failed or crashed on the real code (a wrong assertion, usually).",
    "flaky": "The test passed on the real code in some runs and failed in others.",
    "mutant_build_error": "The test compiled on the real code but not on the mutant. Not a kill.",
    "does_not_kill": "The test also passes on the mutant, or fails there only by timeout, crash, or without entering the mutated function.",
    "not_checkable": "Never accepted, and not a verdict on the test. Either the mutant is in a const fn that a const context needs, so no probe build compiles and reach cannot be proven; or every test target that covers the mutated file fails on the unmodified code (excluded at baseline), so the suite cannot judge it.",
    "suite_regression": "The test kills the mutant, but the crate's suite or a repository check (such as the privacy self-scan) fails with it added.",
}

STAGES = ("validate", "extract", "scan", "place", "build_original", "list", "run_original", "build_mutant",
          "run_mutant", "build_probe", "run_probe", "suite")
# How reach (the test went through the mutated function) was proven, as in
# v3/realwork/accept.py: "probe" in the exact mutant build, or
# "const_fn_demoted_probe" in a second build of the same mutant with the
# `const` of that one fn blanked. None when not proven.
REACH = ("probe", "const_fn_demoted_probe")
PROBE_STAGES = ("build_probe", "run_probe")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


class GradeError(ValueError):
    """The record does not have the mutant grade shape."""


def _need(cond, msg):
    if not cond:
        raise GradeError(msg)


def validate_grade(obj) -> dict:
    _need(isinstance(obj, dict), "grade is not an object")
    _need(obj.get("schema") == SCHEMA, "wrong schema tag")
    cand = obj.get("candidate")
    _need(isinstance(cand, dict), "candidate missing")
    for key in ("model", "task", "sample_id"):
        _need(is_id(cand.get(key)), f"bad candidate.{key}")
    _need(isinstance(cand.get("raw_sha256"), str) and HEX64.match(cand["raw_sha256"]), "bad raw_sha256")
    _need(obj.get("status") in STATUSES, "bad status")
    for key in ("task_hash", "evaluator_hash"):
        _need(isinstance(obj.get(key), str) and HEX64.match(obj[key]), f"bad {key}")
    _need(obj.get("task") is None or isinstance(obj["task"], dict), "bad task")
    _need(isinstance(obj.get("stages"), list), "stages missing")
    for stage in obj["stages"]:
        _need(isinstance(stage, dict) and stage.get("name") in STAGES, "bad stage")
        _need(isinstance(stage.get("ok"), bool), "stage without ok")
    _need(isinstance(obj.get("sources"), dict), "sources missing")
    ext = obj["sources"].get("extracted")
    _need(ext is None or isinstance(ext, str), "bad sources.extracted")
    _need(isinstance(obj.get("rustc_codes"), list), "rustc_codes missing")
    _need(isinstance(obj.get("timing"), dict), "timing missing")
    excl = obj.get("suite_excluded", [])
    _need(isinstance(excl, list) and all(isinstance(e, dict) and isinstance(e.get("target"), str) for e in excl),
          "bad suite_excluded")
    reach = obj.get("reach")
    _need(reach is None or reach in REACH, "bad reach")
    if obj["status"] == "not_checkable":
        _need(reach is None, "not_checkable with a reach")
    if obj["status"] == "accepted":
        ok = {s["name"]: s["ok"] for s in obj["stages"]}
        _need(reach in REACH, "accepted without a reach method")
        need = STAGES if reach == "const_fn_demoted_probe" else [n for n in STAGES if n not in PROBE_STAGES]
        for name in need:
            _need(ok.get(name) is True, f"accepted without a passed {name} stage")
        _need(not obj.get("scan_bypassed"), "accepted with the scan bypassed")
        _need(isinstance(obj.get("target_commit"), str) and len(obj["target_commit"]) == 40,
              "accepted without a target commit")
    return obj
