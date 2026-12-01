#!/usr/bin/env python3
"""Blind the answers. Letters are a pure function of run id + task + model id."""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_solution import extract  # noqa: E402

CAP = 500


def letter_order(run_id: str, task_id: str, model_ids):
    def key(model_id):
        return hashlib.sha256(f"{run_id}:{task_id}:{model_id}".encode()).hexdigest()
    return sorted(model_ids, key=key)


def solution_text(grade_path: Path, entry: str) -> str:
    solution = grade_path.parent / "solution.py"
    if solution.exists() and solution.read_text().strip() and not solution.read_text().startswith("# no function"):
        return solution.read_text()
    completion = grade_path.parent / "completion.txt"
    if completion.exists():
        return extract(completion.read_text(errors="replace"), entry)
    return ""


def main():
    collected = Path(sys.argv[1])
    dest = Path(sys.argv[2])
    run_id = sys.argv[3]
    root = Path(__file__).resolve().parents[1]
    catalog = json.loads((root / "tasks" / "catalog.json").read_text())
    grades = [json.loads(p.read_text()) | {"_path": p} for p in collected.rglob("grade.json")]
    dest.mkdir(parents=True, exist_ok=True)
    key = {"run_id": run_id, "tasks": {}}
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for task in catalog:
        mine = [g for g in grades if g["task"] == task["id"]]
        models = sorted({g["id"] for g in mine})
        ordered = letter_order(run_id, task["id"], models)
        mapping = {}
        blocks = [
            f"Spec: {task['blurb']}",
            "",
            "Candidates:",
        ]
        by_id = {g["id"]: g for g in mine}
        for i, model_id in enumerate(ordered):
            letter = letters[i]
            mapping[letter] = model_id
            code = solution_text(by_id[model_id]["_path"], task["entry"]).strip() or "# no code"
            if len(code) > CAP:
                code = code[:CAP] + "\n# ...truncated for the ballot"
            blocks.append(f"\n{letter}:\n{code}")
        blocks.append("\nReply with one line: BEST <letter>")
        (dest / f"{task['id']}.txt").write_text("\n".join(blocks).strip() + "\n")
        key["tasks"][task["id"]] = mapping
    (dest / "key.json").write_text(json.dumps(key, indent=2) + "\n")
    print(f"wrote {len(catalog)} ballots for run {run_id}")


if __name__ == "__main__":
    main()
