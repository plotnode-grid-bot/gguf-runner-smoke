"""Small shared helpers for rounds: reading data files, finding round folders, the catalog.

Every file read here came out of a workflow artifact, so it is read as data:
size capped, shape checked, never executed.

A round folder (artifact r<N>-eval, made by the evaluate job of v3-round.yml):

    round.json                         what the round was (see merge.round_record)
    eval/grades/<model>/<task>/<s>.json
    eval/evaluation.json, completeness.json, expected.json, board/
    incoming/candidates/<model>/<task>/<s>.json
    incoming/gen/<model>/generation.json

A plan folder (artifact r<N>-plan, made by the prepare job) holds plan.json
only. It is the trace of a round that had nothing to attempt.
"""
import json
from pathlib import Path

from v3.schema.candidate import is_id

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "v3" / "tasks" / "catalog.json"
TASK_TYPE = "write-function"
MAX_ROUNDS = 6
MAX_JSON_BYTES = 20_000_000


def read_json(path, limit=MAX_JSON_BYTES):
    """Parsed JSON, or None when the file is missing, a link, too large or not JSON."""
    try:
        path = Path(path)
        if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
            return None
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def load_catalog(path=CATALOG):
    """{"suite_hash", "tasks": {id: {"family", "subfamily", "version", "task_hash", "eval_task_hash"}}}.

    family is the coarse grouping sets are built by today (suite 2 has three);
    subfamily is the finer one the catalog also carries (31 in suite 2), kept so
    a row can record both and a per-subfamily set needs no catalog archaeology.

    task_hash is the catalog's (v3/taskkit/build_catalog.py). eval_task_hash
    is the evaluator's hash of the same folder (v3/eval/hashing.py), which is
    what grade records and log rows carry. The two are computed differently.
    """
    from v3.eval.hashing import task_hash as eval_task_hash
    path = Path(path)
    data = read_json(path) or {}
    tasks = {}
    for row in data.get("tasks") or []:
        if isinstance(row, dict) and is_id(row.get("id")):
            tdir = path.parent / row["id"]
            tasks[row["id"]] = {"family": row.get("family"), "subfamily": row.get("subfamily"),
                                "version": row.get("version"),
                                "task_hash": row.get("task_hash"),
                                "eval_task_hash": eval_task_hash(tdir) if (tdir / "task.json").is_file() else None}
    return {"suite_hash": data.get("suite_hash"), "tasks": tasks}


def _walk_for(root, name, depth=3):
    root = Path(root)
    found = []
    if not root.is_dir():
        return found
    stack = [(root, 0)]
    while stack:
        d, level = stack.pop()
        f = d / name
        if f.is_file() and not f.is_symlink():
            found.append(d)
        if level < depth:
            for sub in sorted(d.iterdir()):
                if sub.is_dir() and not sub.is_symlink():
                    stack.append((sub, level + 1))
    return found


def valid_round_meta(meta):
    return (isinstance(meta, dict) and isinstance(meta.get("round"), int) and not isinstance(meta["round"], bool)
            and 1 <= meta["round"] <= MAX_ROUNDS and isinstance(meta.get("config"), dict)
            and is_id(meta["config"].get("id")) and is_id(meta["config"].get("model")))


def find_rounds(root, before=None):
    """{round number: folder} for every round folder under root (round.json inside).

    Handles both artifact layouts (straight into root, or root/<artifact name>/).
    With before=R only rounds < R are returned. Two folders claiming one round
    number is an error: nothing is guessed.
    """
    out = {}
    for d in _walk_for(root, "round.json"):
        meta = read_json(d / "round.json")
        if not valid_round_meta(meta):
            continue
        r = meta["round"]
        if before is not None and r >= before:
            continue
        if r in out and out[r] != d:
            raise ValueError(f"two folders claim round {r}: {out[r]} and {d}")
        out[r] = d
    return dict(sorted(out.items()))


def find_plans(root):
    """{round number: plan dict} for every plan.json under root."""
    out = {}
    for d in _walk_for(root, "plan.json"):
        meta = read_json(d / "plan.json")
        if valid_round_meta(meta):
            out.setdefault(meta["round"], meta)
    return dict(sorted(out.items()))


def grade_files(grades_dir, model, tasks=None):
    """Yield (task, sample_id, path) for grades/<model>/<task>/<sample>.json."""
    base = Path(grades_dir) / model
    if not is_id(model) or not base.is_dir():
        return
    for tdir in sorted(base.iterdir()):
        if not tdir.is_dir() or tdir.is_symlink() or not is_id(tdir.name):
            continue
        if tasks is not None and tdir.name not in tasks:
            continue
        for f in sorted(tdir.glob("*.json")):
            sid = f.name[:-5]
            if is_id(sid) and not f.is_symlink():
                yield tdir.name, sid, f


def sample_index(sample_id):
    """s3 -> 3; anything else -> None."""
    if isinstance(sample_id, str) and sample_id[:1] == "s" and sample_id[1:].isdigit():
        return int(sample_id[1:])
    return None


def write_outputs(path, pairs):
    """Append key=value lines for GITHUB_OUTPUT. Values must be one line."""
    if not path:
        return
    with open(path, "a", encoding="utf-8") as fh:
        for key, value in pairs:
            text = value if isinstance(value, str) else json.dumps(value, separators=(",", ":"))
            if "\n" in text:
                raise ValueError(f"output {key} has a newline")
            fh.write(f"{key}={text}\n")
