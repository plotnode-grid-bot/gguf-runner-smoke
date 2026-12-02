#!/usr/bin/env python3
"""Ask one already-downloaded model to vote on every ballot."""
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parse_vote import parse_vote  # noqa: E402

mid = sys.argv[1]
env_file = Path("/tmp/model.env").read_text()
gguf = shlex.split(dict(line.split("=", 1) for line in env_file.splitlines() if "=" in line)["FILE"])[0]
out = {"id": mid, "votes": {}}
threads = str(os.cpu_count() or 1)
vote_dir = Path("results") / mid / "votes"
vote_dir.mkdir(parents=True, exist_ok=True)

for ballot in sorted(Path("ballots").glob("*.txt")):
    dest = vote_dir / f"{ballot.stem}.txt"
    cmd = [
        "llama-bin/llama-cli",
        "-m", f"models/{gguf}",
        "-ngl", "0",
        "-t", threads,
        "-c", "2048",
        "-n", "32",
        "--temp", "0",
        "--seed", "1",
        "--reasoning", "off",
        "--single-turn",
        "--simple-io",
        "--no-display-prompt",
        "-sysf", "prompts/system-vote.txt",
        "-f", str(ballot),
    ]
    proc = subprocess.run(
        cmd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=480,
        check=False,
    )
    dest.write_text(proc.stdout or "")
    dest.with_suffix(".err").write_text(proc.stderr or "")
    letter = parse_vote(proc.stdout or "")
    out["votes"][ballot.stem] = letter
    print(mid, ballot.stem, letter, "exit", proc.returncode)

(Path("results") / mid / "vote.json").write_text(json.dumps(out, indent=2) + "\n")
