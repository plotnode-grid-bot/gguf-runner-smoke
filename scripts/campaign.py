#!/usr/bin/env python3
"""One challenger, then maybe the next. Does not try every combination of eight.

Tests still decide. This script only chooses who plays, applies a swap the
roster policy already accepted, and splices that one row into the suite board
so the other seven are not re-run.
"""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rank import catalog_ids, copy_completions, load_rows, markdown, split_rows, suite_sha, write_jsonl  # noqa: E402
from roster import apply_swap, decision as roster_decision, pick_slot, with_challenger  # noqa: E402

MAX_BUDGET = 40
SIDECARS = (
    "completion.txt",
    "solution.py",
    "solution.rs",
    "time.txt",
    "stderr.txt",
    "test-out.txt",
    "llama.log",
)


def load_json(path: Path, default):
    if not path.is_file():
        return default
    return json.loads(path.read_text())


def baseline_path(root: Path, suite: str) -> Path:
    if suite == "python":
        return root / "results" / "latest" / "leaderboard.json"
    if suite == "rust":
        return root / "results" / "rust" / "latest" / "leaderboard.json"
    raise ValueError(f"unknown suite {suite}")


def latest_dir(root: Path, suite: str) -> Path:
    return baseline_path(root, suite).parent


def skipped_ids(root: Path, suite_hash: str):
    """Challengers already judged, and incumbents a swap already removed."""
    skipped = set()
    search = root / "results" / "search"
    if not search.is_dir():
        return skipped
    for path in search.glob("*/decision.json"):
        try:
            data = json.loads(path.read_text())
        except json.JSONDecodeError:
            continue
        if data.get("suite") != suite_hash:
            continue
        if data.get("challenger"):
            skipped.add(data["challenger"])
        if data.get("accept") and data.get("replace"):
            skipped.add(data["replace"])
    return skipped


def waiting(root: Path):
    """pool.json first, then candidates.json. First copy of an id wins."""
    ordered = []
    seen = set()
    for name in ("pool.json", "candidates.json"):
        for model in load_json(root / name, []):
            if model["id"] in seen:
                continue
            seen.add(model["id"])
            ordered.append(model)
    return ordered


def next_match(root: Path, suite: str):
    path = baseline_path(root, suite)
    digest = suite_sha(root, suite)
    if not path.is_file():
        return {"done": True, "reason": f"no baseline at {path}", "suite": digest}
    board = json.loads(path.read_text())
    have = board.get("meta", {}).get("suite")
    if have != digest:
        return {
            "done": True,
            "reason": f"baseline suite hash {have} != tree {digest}",
            "suite": digest,
        }
    roster = {m["id"] for m in load_json(root / "models.json", [])}
    skipped = skipped_ids(root, digest)
    pending = [
        m for m in waiting(root)
        if m["id"] not in roster and m["id"] not in skipped
    ]
    if not pending:
        return {"done": True, "reason": "no untried challenger", "suite": digest}
    slot = pick_slot(board["rows"])
    challenger = pending[0]["id"]
    if challenger == slot:
        return {"done": True, "reason": "next challenger is already the weakest slot", "suite": digest}
    return {
        "done": False,
        "challenger": challenger,
        "replace": slot,
        "suite": digest,
        "reason": "next untried challenger against the weakest slot",
    }


def _grades(collected: Path):
    if not collected.is_dir():
        return []
    rows = []
    for path in collected.rglob("grade.json"):
        rows.append((path, json.loads(path.read_text())))
    return rows


def _install(latest: Path, collected: Path):
    found = _grades(collected)
    ids = sorted({grade["id"] for _, grade in found})
    if len(ids) != 1:
        raise ValueError(f"expected one challenger in the artifact, found {ids}")
    for path, grade in found:
        dest = latest / grade["id"]
        dest.mkdir(parents=True, exist_ok=True)
        task = grade["task"]
        (dest / f"{task}.grade.json").write_text(json.dumps(grade, indent=2) + "\n")
        for name in SIDECARS:
            src = path.parent / name
            if src.is_file():
                (dest / f"{task}.{name}").write_text(src.read_text(errors="replace"))
        for name in ("machine.json", "protocol.json"):
            src = path.parent.parent / name
            if src.is_file():
                (dest / name).write_text(src.read_text(errors="replace"))
    return ids[0]


def _stage(latest: Path, scratch: Path):
    scratch.mkdir(parents=True, exist_ok=True)
    grades = list(latest.glob("*/*.grade.json"))
    if not grades:
        raise ValueError(f"no published grades under {latest}")
    for grade_path in grades:
        grade = json.loads(grade_path.read_text())
        slot = scratch / grade["id"] / grade["task"]
        slot.mkdir(parents=True, exist_ok=True)
        (slot / "grade.json").write_text(json.dumps(grade, indent=2) + "\n")
        task = grade["task"]
        for name in SIDECARS:
            src = grade_path.parent / f"{task}.{name}"
            if src.is_file():
                (slot / name).write_text(src.read_text(errors="replace"))
        for name in ("machine.json", "protocol.json"):
            src = grade_path.parent / name
            if src.is_file() and not (scratch / grade["id"] / name).exists():
                (scratch / grade["id"]).mkdir(parents=True, exist_ok=True)
                (scratch / grade["id"] / name).write_text(src.read_text(errors="replace"))


def splice_board(root: Path, suite: str, replace_id: str, collected: Path, challenger_id: str):
    """Drop one model, install the challenger, rebuild the board. No re-inference."""
    latest = latest_dir(root, suite)
    board_path = latest / "leaderboard.json"
    previous = json.loads(board_path.read_text())
    digest = suite_sha(root, suite)
    if previous.get("meta", {}).get("suite") != digest:
        raise ValueError("suite hash mismatch; refusing to splice")
    incumbent = latest / replace_id
    if incumbent.is_dir():
        shutil.rmtree(incumbent)
    installed = _install(latest, collected)
    if installed != challenger_id:
        raise ValueError(f"artifact id {installed} != challenger {challenger_id}")
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp) / "in"
        out = Path(tmp) / "out"
        _stage(latest, scratch)
        all_rows = load_rows(scratch, catalog_ids(root, suite))
        rows, incomplete = split_rows(all_rows)
        meta = {
            "run_id": os.environ.get("GITHUB_RUN_ID", ""),
            "sha": os.environ.get("GITHUB_SHA", ""),
            "wave": "search",
            "suite_name": suite,
            "suite": digest,
            "repository": os.environ.get("GITHUB_REPOSITORY", ""),
            "spliced_from": previous.get("meta", {}).get("run_id"),
            "replaced": replace_id,
            "challenger": challenger_id,
        }
        out.mkdir()
        (out / "leaderboard.json").write_text(json.dumps({"meta": meta, "rows": rows, "incomplete": incomplete}, indent=2) + "\n")
        text = markdown(rows, meta, incomplete)
        text += (
            f"\nSpliced by search run `{meta['run_id'] or 'local'}`: "
            f"`{challenger_id}` replaced `{replace_id}`. "
            f"The other rows are from run `{meta['spliced_from']}` and were not re-run.\n"
        )
        (out / "leaderboard.md").write_text(text)
        write_jsonl(all_rows, out)
        copy_completions(scratch, out)
        for child in list(latest.iterdir()):
            if child.is_dir():
                shutil.rmtree(child)
            elif child.is_file():
                child.unlink()
        for child in out.iterdir():
            shutil.move(str(child), str(latest / child.name))
    return meta


def judge(root: Path, suite: str, replace_id: str, challenger_id: str, collected: Path):
    digest = suite_sha(root, suite)
    path = baseline_path(root, suite)
    decision = {
        "accept": False,
        "no_decision": False,
        "reason": "",
        "replace": replace_id,
        "challenger": challenger_id,
        "suite": digest,
        "suite_name": suite,
        "baseline_run": None,
    }
    grades = _grades(collected)
    if not path.is_file():
        decision["reason"] = f"no baseline at {path}"
    elif not grades:
        decision["no_decision"] = True
        decision["reason"] = "no grades; generate failed or the artifact was empty"
    else:
        baseline = json.loads(path.read_text())
        decision["baseline_run"] = baseline.get("meta", {}).get("run_id")
        if baseline.get("meta", {}).get("suite") != digest:
            decision["reason"] = "suite hash differs from the baseline; not comparable"
        else:
            rows = baseline["rows"]
            ids = {row["id"] for row in rows}
            if replace_id not in ids:
                replace_id = pick_slot(rows)
                decision["replace"] = replace_id
                decision["replace_reassigned"] = True
            incumbent = next(row for row in rows if row["id"] == replace_id)
            challenger_rows = load_rows(collected, catalog_ids(root, suite))
            matched = [row for row in challenger_rows if row["id"] == challenger_id]
            if len(matched) != 1:
                decision["no_decision"] = True
                decision["reason"] = f"challenger row missing in artifact ({[r['id'] for r in challenger_rows]})"
            else:
                verdict = roster_decision(matched[0], incumbent)
                accept = verdict["accept"]
                decision["no_decision"] = verdict["no_decision"]
                decision["reason"] = verdict["reason"]
                decision["accept"] = accept
                decision["incumbent"] = {
                    "tasks_passed": incumbent["tasks_passed"],
                    "tests_passed": incumbent["tests_passed"],
                    "gen_tps": incumbent.get("gen_tps"),
                }
                decision["challenger_score"] = {
                    "tasks_passed": matched[0]["tasks_passed"],
                    "tests_passed": matched[0]["tests_passed"],
                    "gen_tps": matched[0].get("gen_tps"),
                }
                if accept:
                    models = load_json(root / "models.json", [])
                    pool = load_json(root / "pool.json", [])
                    candidates = load_json(root / "candidates.json", [])
                    try:
                        pool = with_challenger(pool, candidates, challenger_id)
                        models, pool = apply_swap(models, pool, replace_id, challenger_id)
                        (root / "models.json").write_text(json.dumps(models, indent=2) + "\n")
                        (root / "pool.json").write_text(json.dumps(pool, indent=2) + "\n")
                        splice_board(root, suite, replace_id, collected, challenger_id)
                    except (ValueError, OSError) as exc:
                        decision["accept"] = False
                        decision["reason"] = f"not applied: {exc}"
    run = os.environ.get("GITHUB_RUN_ID", "local")
    dest = root / "results" / "search" / run
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "decision.json").write_text(json.dumps(decision, indent=2) + "\n")
    return decision


def chain_plan(root: Path, suite: str, chain, budget):
    if str(chain).strip().lower() not in {"1", "true", "yes"}:
        return {"dispatch": False, "reason": "chain off"}
    try:
        count = int(str(budget).strip() or "1")
    except ValueError:
        return {"dispatch": False, "reason": "bad budget"}
    count = max(0, min(count, MAX_BUDGET))
    left = count - 1
    if left <= 0:
        return {"dispatch": False, "reason": "budget spent"}
    nxt = next_match(root, suite)
    if nxt.get("done"):
        return {"dispatch": False, "reason": nxt.get("reason"), "suite": nxt.get("suite")}
    return {
        "dispatch": True,
        "challenger": nxt["challenger"],
        "suite": suite,
        "budget": str(left),
        "reason": nxt["reason"],
    }


def main():
    command = sys.argv[1]
    if command == "next":
        print(json.dumps(next_match(Path(sys.argv[2]), sys.argv[3])))
        return
    if command == "judge":
        root, suite, replace_id, challenger_id, collected = sys.argv[2:7]
        print(json.dumps(judge(Path(root), suite, replace_id, challenger_id, Path(collected))))
        return
    if command == "chain":
        root, suite, chain, budget = sys.argv[2:6]
        print(json.dumps(chain_plan(Path(root), suite, chain, budget)))
        return
    raise SystemExit(f"unknown command {command}")


if __name__ == "__main__":
    main()
