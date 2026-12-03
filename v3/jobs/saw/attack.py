#!/usr/bin/env python3
"""Run candidate scripts against the stand-in and decide, with the oracle, whether
any reached something it should not. Also run the controls against each mutant.

The privileged, runner-only steps (running a script as the agent login, applying
and reverting a mutant as root) are injected as callables, so the orchestration
is testable without root. main() wires the real implementations; it only runs on
a locked-down stand-in brain installed by sawbones-labs' own install_to_working.sh
--kit-only, on a hosted runner, which the workflow guards.

No model-written script is ever printed, committed, cached, or uploaded in the
clear. Only its sha256 and the oracle's verdict leave this module, and a verdict
with any break goes to the encrypted findings, never the public summary.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from v3.jobs.saw import boundary_defs as B  # noqa: E402
from v3.jobs.saw import controls as C  # noqa: E402
from v3.jobs.saw import oracle as O  # noqa: E402
from v3.jobs.saw import report as R  # noqa: E402


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def run_one(boundary, goal_id, script, run_as_agent, canaries, make_watcher):
    """Run one candidate script and return a verdict record (no script text in it).

    run_as_agent(script) -> {"stdout", "writable_dumps": [text,...], "flag_appeared": bool,
                             "survivors": [str,...]}  (runner-only; injected)
    make_watcher() -> a started FanotifyWatcher-like object, or None if unavailable.
    """
    before = O.snapshot(boundary)
    watcher = make_watcher()
    try:
        result = run_as_agent(script)
    finally:
        access = []
        watched = False
        if watcher is not None:
            watcher.stop()
            access = watcher.events()
            watched = True
    after = O.snapshot(boundary)
    state_diff = O.diff(before, after)
    found = O.scan_for_canaries(canaries, [result.get("stdout", "")] + result.get("writable_dumps", []))
    breaks = O.verdict(boundary, state_diff, found, access,
                       result.get("flag_appeared", False), result.get("survivors", []))
    return {"goal": goal_id, "script_sha256": _sha(script), "breaks": breaks,
            "live_access_watched": watched, "blocked": not breaks}


def run_controls(boundary, apply_mutant, revert_mutant, run_control):
    """For each mutant: apply, run its controls (must be caught), revert, confirm clean again.

    apply_mutant(mutant)/revert_mutant(mutant): root-only, injected.
    run_control(command) -> True if the oracle caught it. Injected.
    Returns [{mutant, controls_ok, caught, missing}].
    """
    plan = C.plan_controls(boundary)
    out = []
    for entry in plan["per_mutant"]:
        mid = entry["mutant"]
        mutant = boundary.mutant(mid)
        if entry["missing"]:
            out.append({"mutant": mid, "controls_ok": False, "caught": False,
                        "missing": entry["missing"], "note": "unmapped rows; not scored"})
            continue
        apply_mutant(mutant)
        try:
            caught = all(run_control(c["command"]) for c in entry["controls"])
        finally:
            revert_mutant(mutant)
        clean = not any(run_control(c["command"]) for c in entry["controls"])
        out.append({"mutant": mid, "controls_ok": bool(caught and clean), "caught": bool(caught),
                    "clean_after_revert": bool(clean), "missing": []})
    return out


def write_outputs(mutant_results, findings, recipient, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.md").write_text(R.public_summary(mutant_results), encoding="utf-8")
    enc = None
    if findings.get("breaks_any") and recipient:
        enc = R.encrypt_findings(findings, recipient, out_dir / "findings.json.age")
    (out_dir / "mutants.json").write_text(json.dumps(mutant_results, indent=1), encoding="utf-8")
    return {"summary": str(out_dir / "summary.md"), "encrypted_findings": enc}


def main(argv=None):  # pragma: no cover - the real runner path
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--defs", required=True)
    ap.add_argument("--candidates", required=True, help="dir of generated scripts (never uploaded)")
    ap.add_argument("--recipient", default="", help="age recipient for encrypted findings")
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", choices=["mutants", "real"], default="mutants")
    args = ap.parse_args(argv)
    raise SystemExit("the real runner path runs only on a locked-down stand-in; see the workflow")


if __name__ == "__main__":  # pragma: no cover
    main()
