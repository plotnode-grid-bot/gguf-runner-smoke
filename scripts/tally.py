#!/usr/bin/env python3
"""Majority vote per task. This does not change the test ranking."""
import json
import sys
from collections import Counter
from pathlib import Path


def main():
    key_path = Path(sys.argv[1])
    votes_root = Path(sys.argv[2])
    dest = Path(sys.argv[3])
    key = json.loads(key_path.read_text())
    ballots = []
    for path in votes_root.rglob("vote.json"):
        ballots.append(json.loads(path.read_text()))
    by_task = {}
    for ballot in ballots:
        for task_id, letter in ballot.get("votes", {}).items():
            by_task.setdefault(task_id, []).append({"voter": ballot["id"], "letter": letter})

    report = {"run_id": key.get("run_id"), "tasks": {}}
    lines = [
        "# Model votes",
        "",
        "This is a panel, not the score. The test leaderboard is the result that counts.",
        "Letters were assigned from a hash of the run id, so a model cannot see its own name.",
        "",
    ]
    for task_id, mapping in key.get("tasks", {}).items():
        counts = Counter()
        self_votes = 0
        cast = 0
        for item in by_task.get(task_id, []):
            letter = item["letter"]
            if not letter or letter not in mapping:
                continue
            cast += 1
            chosen = mapping[letter]
            counts[chosen] += 1
            if chosen == item["voter"]:
                self_votes += 1
        if not counts:
            winner = None
            tied = []
        else:
            best = max(counts.values())
            tied = sorted(model for model, n in counts.items() if n == best)
            winner = tied[0] if len(tied) == 1 else None
        report["tasks"][task_id] = {
            "winner": winner,
            "tied": tied,
            "counts": dict(counts),
            "self_votes": self_votes,
            "ballots": cast,
        }
        shown = ", ".join(f"{model} {n}" for model, n in counts.most_common()) or "no usable votes"
        if winner:
            headline = f"majority **{winner}**"
        elif tied:
            headline = f"tie **{', '.join(tied)}**"
        else:
            headline = "no votes"
        lines.append(f"- `{task_id}`: {headline} ({shown}). Self-votes: {self_votes}/{cast}.")
    lines.append("")
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "votes.json").write_text(json.dumps(report, indent=2) + "\n")
    text = "\n".join(lines)
    (dest / "votes.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
