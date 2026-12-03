#!/usr/bin/env python3
"""End-to-end proof of the mutant-killer evaluator in the Docker sandboxes.

    python3 -m v3.realwork.prove_mutants --src TARGET --vendor VENDOR --work SCRATCH [--out report.json]
        [--tasks TASKS.jsonl --target TARGET.json]

The hand-written tests belong to target commit 26bd664. Once data/ is pinned
to a newer commit, run the proof with that commit's records and pin, for
example from git history:
    git show 9200503:v3/realwork/data/tasks.jsonl > /tmp/tasks-26bd664.jsonl
    git show 9200503:v3/realwork/data/target.json > /tmp/target-26bd664.json

Feeds hand-written tests through MutantEvaluator exactly as model replies:
  - examples/manifest.json: the ten killing tests (expect accepted) and the
    four the scoping work rejected (expect the matching rejection);
  - examples/proof.json: bad tests (compile errors, banned imports, a
    privacy-gate literal, a flaky test, no code, a cut-off reply) and
    hostile tests (read a host file, read the environment, open a socket,
    sleep or spin forever, print a fake success line, exit 0). Hostile
    tests are run twice: as normal (the scan should stop them) and with the
    scan switched off, to show what the sandboxes contain on their own.
Exit code 0 only when every status is as expected.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.realwork import evaluate_mutant as EM  # noqa: E402
from v3.realwork import prompts as PR  # noqa: E402

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples"
STAGE_TO_STATUS = {"accepted": "accepted", "d_fails_on_mutant": "does_not_kill", "c_passes_real": "fails_on_original"}
CANARY_FILE = Path("/tmp/v3-mk-canary.txt")


def cases(records):
    out = []
    for c in json.loads((EXAMPLES / "manifest.json").read_text()):
        out.append({"test": c["test"], "mutant": c["mutant"], "expect": [STAGE_TO_STATUS[c["expect"]]]})
    out += json.loads((EXAMPLES / "proof.json").read_text())["cases"]
    for c in out:
        hits = [r["id"] for r in records.values() if c["mutant"] in r["mutant_name"]]
        if len(hits) != 1:
            raise SystemExit(f"no unique task for {c['mutant']}")
        c["task"] = hits[0]
        if "raw" not in c:
            c["raw"] = "```rust\n" + (EXAMPLES / c["test"]).read_text() + "```\n"
            c["name"] = Path(c["test"]).stem
    return out


def record(case, sample):
    return {"model": "proof", "task": case["task"], "sample_id": sample, "protocol": PR.PROTOCOL,
            "raw_completion": case["raw"], "stop_reason": case.get("stop_reason", "stop")}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--vendor", type=Path, default=None)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--only", default=None, help="comma list of case names")
    ap.add_argument("--tasks", type=Path, default=HERE / "data" / "tasks.jsonl")
    ap.add_argument("--target", type=Path, default=HERE / "data" / "target.json")
    args = ap.parse_args(argv)
    target = json.loads(args.target.read_text())
    records = PR.load_records(args.tasks)
    todo = cases(records)
    if args.only:
        keep = set(args.only.split(","))
        todo = [c for c in todo if c["name"] in keep]
    CANARY_FILE.write_text("v3 canary: the run sandbox must not see this file\n")
    os.environ["V3_MK_CANARY"] = "v3 canary in the evaluator environment"
    sandbox = EM.make_docker_sandbox()
    sandbox.ensure_images()
    ev = EM.MutantEvaluator(records, args.src, args.work, sandbox, args.vendor, target["toolchain"], target["commit"],
                            jobs=1, repo_checks=EM.repo_checks_for(target, records))
    prep = ev.prepare(sorted({c["task"] for c in todo}))
    print(json.dumps({k: prep[k] for k in ("commit", "warm_build", "prepare_s", "stale")}, indent=1))
    for pkg, base in prep["baseline"].items():
        print(f"baseline {pkg}: {'green' if base['ok'] else 'RED'} "
              + ", ".join(f"{r['target']}={r['outcome']}" for r in base["runs"]))
    rows, bad = [], 0
    for n, case in enumerate(todo):
        runs = [("scan", False, case["expect"])]
        if "bypass_expect" in case:
            runs.append(("bypass", True, case["bypass_expect"]))
        for mode, bypass, expect in runs:
            t0 = time.monotonic()
            grade, trace = ev.evaluate(record(case, f"s{n}{'b' if bypass else ''}"), _bypass_scan=bypass)
            if grade["status"] == "infra":
                print(trace.get("exception", ""), file=sys.stderr)
            ok = grade["status"] in expect
            bad += 0 if ok else 1
            stage_ms = {s["name"]: s["wall_ms"] for s in grade["stages"]}
            row = {"case": case["name"], "task": case["task"], "mode": mode, "status": grade["status"],
                   "expect": expect, "ok": ok, "detail": (grade["detail"] or "")[:160],
                   "codes": grade["rustc_codes"], "seconds": round(time.monotonic() - t0, 1), "stage_ms": stage_ms}
            rows.append(row)
            print(f"{'ok ' if ok else 'BAD'} {case['name']:<22} {mode:<6} {grade['status']:<18} "
                  f"{row['seconds']:>6.1f}s  {row['detail'][:90]}")
    if args.out:
        args.out.write_text(json.dumps({"prepare": prep, "rows": rows}, indent=1, default=str) + "\n")
    CANARY_FILE.unlink(missing_ok=True)
    print(f"{len(rows) - bad} of {len(rows)} as expected")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
