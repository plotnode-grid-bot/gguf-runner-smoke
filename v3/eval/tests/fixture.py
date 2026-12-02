"""Shared helpers for tests that run the pipeline on the fixture task."""
import shutil
from pathlib import Path

from v3.eval.evaluate import Evaluator, load_tasks
from v3.eval.hashing import evaluator_hash

TESTDATA = Path(__file__).resolve().parents[1] / "testdata"
TASKS = TESTDATA / "tasks"
TASKKIT = TESTDATA / "taskkit"
HOSTILE = TESTDATA / "hostile"


def have_cargo() -> bool:
    return shutil.which("cargo") is not None


def record(name_or_source, sample="s1", stop_reason="stop", fenced=True, **extra):
    path = HOSTILE / f"{name_or_source}.rs"
    source = path.read_text() if path.is_file() else name_or_source
    raw = f"Here is my answer.\n```rust\n{source}```\n" if fenced else source
    rec = {"model": "fixture-model", "task": "clamp_add", "sample_id": sample, "protocol": "test",
           "raw_completion": raw, "stop_reason": stop_reason}
    rec.update(extra)
    return rec


def evaluator(sandbox, cases=50, run_timeout=60, **kw):
    return Evaluator(load_tasks(TASKS), TASKKIT, sandbox, evaluator_hash(TASKKIT), seed=7, cases=cases,
                     run_timeout=run_timeout, **kw)
