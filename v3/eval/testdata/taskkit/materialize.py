#!/usr/bin/env python3
"""Stand-in for v3/taskkit/materialize.py, used only by the evaluator tests.

Follows "Contract change 2" in v3/CONTRACT.md:
  materialize_candidate(task_dir, source, out): crates candidate + runner, no reference.
  materialize_judge(task_dir, out): crates reference + judge, trusted sources only.
The real one is owned by the task tooling.
"""
import json
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
PROFILE = """
[profile.release]
opt-level = 1
overflow-checks = true
debug-assertions = true
panic = "unwind"
"""


def _lib(name):
    return f'[package]\nname = "{name}"\nversion = "0.1.0"\nedition = "2021"\n\n[lib]\npath = "src/lib.rs"\n'


def _bin(name, dep, feature):
    return (f'[package]\nname = "{name}"\nversion = "0.1.0"\nedition = "2021"\n\n'
            f'[[bin]]\nname = "{name}"\npath = "src/main.rs"\n\n'
            f'[features]\ndefault = ["{feature}"]\nrunner = []\njudge = []\n\n'
            f'[dependencies]\n{dep} = {{ path = "../{dep}" }}\n')


def _common(task_dir, out, bin_name, main_file, lib_name, lib_source, dep_feature):
    task = json.loads((Path(task_dir) / "task.json").read_text())
    for crate in (lib_name, bin_name):
        (out / crate / "src").mkdir(parents=True, exist_ok=True)
    (out / "Cargo.toml").write_text(f'[workspace]\nresolver = "2"\nmembers = ["{lib_name}", "{bin_name}"]\n' + PROFILE)
    (out / lib_name / "Cargo.toml").write_text(_lib(lib_name))
    (out / lib_name / "src" / "lib.rs").write_text(lib_source)
    src = out / bin_name / "src"
    (out / bin_name / "Cargo.toml").write_text(_bin(bin_name, lib_name, dep_feature))
    (src / "main.rs").write_text((KIT / main_file).read_text())
    (src / "common.rs").write_text((KIT / "common.rs").read_text())
    (src / "driver.rs").write_text((Path(task_dir) / "driver.rs").read_text())
    (src / "task_meta.rs").write_text(
        f"pub const TASK_ID: &str = {json.dumps(task['id'])};\n"
        f"pub const CASE_TIMEOUT_MS: u64 = {int(task['case_timeout_ms'])};\n")
    return out


def materialize_candidate(task_dir, candidate_source, out_dir):
    return _common(task_dir, Path(out_dir), "runner", "runner_main.rs", "candidate", candidate_source, "runner")


def materialize_judge(task_dir, out_dir):
    ref = (Path(task_dir) / "reference.rs").read_text()
    return _common(task_dir, Path(out_dir), "judge", "judge_main.rs", "reference", ref, "judge")


if __name__ == "__main__":
    if sys.argv[1] == "candidate":
        materialize_candidate(sys.argv[2], Path(sys.argv[3]).read_text(), sys.argv[4])
    else:
        materialize_judge(sys.argv[2], sys.argv[3])
