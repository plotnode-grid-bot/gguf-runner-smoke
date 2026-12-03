"""Read the judge's verdict from its stdout.

The judge is trusted code (reference + driver, no candidate code), but it
parses the runner's outputs file, which is untrusted bytes. So its result is
still checked: only the last `CHECKER_RESULT ` line counts, every field is
type checked and cross checked against what was asked (task, mode, seed, case
count). Anything else is "unparseable", which the evaluator turns into infra,
never a pass.

The runner's own stdout and stderr are never read for a verdict.
"""
import json

MARKER = "CHECKER_RESULT "
COUNTS = ("cases_planned", "cases_run", "mismatches", "panics", "missing")


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def last_result(stdout: str):
    lines = [ln for ln in stdout.splitlines() if ln.startswith(MARKER)]
    if not lines:
        return None
    try:
        obj = json.loads(lines[-1][len(MARKER):])
    except ValueError:
        return None
    return obj if isinstance(obj, dict) else None


def parse(stdout: str, task_id: str, mode: str, seed: int, min_cases: int):
    """Return (result, None) or (None, reason)."""
    r = last_result(stdout)
    if r is None:
        return None, "no readable result line"
    for key in COUNTS:
        if not _is_int(r.get(key)):
            return None, f"bad {key}"
    if not isinstance(r.get("timed_out"), bool) or not isinstance(r.get("failures"), list):
        return None, "bad timed_out or failures"
    if r.get("task") != task_id or r.get("mode") != mode:
        return None, "task or mode does not match"
    if mode == "hidden" and r.get("seed") != seed:
        return None, "seed does not match"
    if r["cases_planned"] < max(1, min_cases) or r["cases_run"] > r["cases_planned"]:
        return None, "case counts out of range"
    # The judge reports the first missing case (the runner stopped before it) as a
    # mismatch with got MISSING, so mismatches may be one more than cases run.
    if r["mismatches"] > r["cases_run"] + (1 if r["missing"] > 0 else 0) or r["panics"] > r["cases_run"]:
        return None, "counts exceed cases run"
    if r["cases_run"] + r["missing"] != r["cases_planned"]:
        return None, "run plus missing is not planned"
    return r, None


def passed(result) -> bool:
    return (result["cases_run"] == result["cases_planned"] and result["missing"] == 0
            and result["mismatches"] == 0 and result["panics"] == 0 and not result["timed_out"])


def clean_failures(result, keep_inputs: bool):
    """Failures for the grade record. Hidden inputs and answers are dropped unless asked."""
    out = []
    for f in result.get("failures", [])[:5]:
        if not isinstance(f, dict):
            continue
        item = {"index": f.get("index") if _is_int(f.get("index")) else None}
        if keep_inputs:
            for key in ("input", "got", "want"):
                item[key] = str(f.get(key, ""))[:300]
        out.append(item)
    return out
