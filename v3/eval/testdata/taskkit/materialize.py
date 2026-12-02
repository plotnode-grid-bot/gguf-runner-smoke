#!/usr/bin/env python3
"""Stand-in for v3/taskkit/materialize.py, used only by the evaluator tests.

It writes the workspace layout from v3/CONTRACT.md for (task, candidate
source). The real one is owned by the task tooling.
"""
import json
import sys
from pathlib import Path

PROFILE = """
[profile.release]
opt-level = 1
overflow-checks = true
debug-assertions = true
panic = "unwind"
"""


def _lib(name: str) -> str:
    return f'[package]\nname = "{name}"\nversion = "0.1.0"\nedition = "2021"\n\n[lib]\npath = "src/lib.rs"\n'


def materialize(task_dir, candidate_source: str, out_dir) -> Path:
    task_dir, out = Path(task_dir), Path(out_dir)
    task = json.loads((task_dir / "task.json").read_text())
    kit = Path(__file__).resolve().parent
    for crate in ("candidate", "reference", "checker"):
        (out / crate / "src").mkdir(parents=True, exist_ok=True)
    (out / "Cargo.toml").write_text(
        '[workspace]\nresolver = "2"\nmembers = ["candidate", "reference", "checker"]\n' + PROFILE
    )
    (out / "candidate" / "Cargo.toml").write_text(_lib("candidate"))
    (out / "candidate" / "src" / "lib.rs").write_text(candidate_source)
    (out / "reference" / "Cargo.toml").write_text(_lib("reference"))
    (out / "reference" / "src" / "lib.rs").write_text((task_dir / "reference.rs").read_text())
    (out / "checker" / "Cargo.toml").write_text(
        '[package]\nname = "checker"\nversion = "0.1.0"\nedition = "2021"\n\n'
        '[[bin]]\nname = "checker"\npath = "src/main.rs"\n\n[dependencies]\n'
        'candidate = { path = "../candidate" }\nreference = { path = "../reference" }\n'
    )
    (out / "checker" / "src" / "main.rs").write_text((kit / "checker_main.rs").read_text())
    (out / "checker" / "src" / "driver.rs").write_text((task_dir / "driver.rs").read_text())
    (out / "checker" / "src" / "config.rs").write_text(
        f"pub const TASK_ID: &str = {json.dumps(task['id'])};\n"
        f"pub const CASE_TIMEOUT_MS: u64 = {int(task['case_timeout_ms'])};\n"
    )
    return out


if __name__ == "__main__":
    materialize(sys.argv[1], Path(sys.argv[2]).read_text(), sys.argv[3])
