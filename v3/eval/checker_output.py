"""Read the checker's verdict from its stdout.

The checker binary runs candidate code in its own process, and that code can
print anything, including a line that looks like a result. So:

- The evaluator passes a fresh random nonce on the checker's command line.
  Candidate code cannot read argv (std::env is banned by the scan) and cannot
  guess 128 random bits.
- Only `CHECKER_RESULT ` lines whose JSON carries that nonce count. Other
  marker lines are ignored. Exactly one such line must exist.
- The marker may appear after other text on the same line (a candidate can
  print without a newline), so the line is read from the marker onward.
- Every field is type checked and cross checked against what was asked
  (task, mode, seed, case count). Anything else is "unparseable", which the
  evaluator turns into infra, never a pass.
"""
import json

MARKER = "CHECKER_RESULT "


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def find_results(stdout: str, nonce: str):
    found = []
    pos = 0
    while True:
        at = stdout.find(MARKER, pos)
        if at < 0:
            return found
        end = stdout.find("\n", at)
        end = len(stdout) if end < 0 else end
        pos = at + len(MARKER)
        try:
            obj = json.loads(stdout[at + len(MARKER):end])
        except ValueError:
            continue
        if isinstance(obj, dict) and obj.get("nonce") == nonce:
            found.append(obj)


def parse(stdout: str, nonce: str, task_id: str, mode: str, seed: int, min_cases: int):
    """Return (result, None) or (None, reason)."""
    found = find_results(stdout, nonce)
    if not found:
        return None, "no result line with the nonce"
    if len(found) > 1:
        return None, "more than one result line with the nonce"
    r = found[0]
    for key in ("cases_planned", "cases_run", "mismatches", "panics"):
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
    if r["mismatches"] > r["cases_run"] or r["panics"] > r["cases_run"]:
        return None, "counts exceed cases run"
    return r, None


def passed(result) -> bool:
    return (result["cases_run"] == result["cases_planned"] and result["mismatches"] == 0
            and result["panics"] == 0 and not result["timed_out"])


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
