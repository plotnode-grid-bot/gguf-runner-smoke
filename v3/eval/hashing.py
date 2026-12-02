"""Content hashes for tasks and for the evaluator itself."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {"__pycache__", "tests", "testdata", "tools", "target"}


def _files(base: Path, skip_dirs):
    for path in sorted(base.rglob("*")):
        rel = path.relative_to(base)
        if any(part in skip_dirs for part in rel.parts[:-1]) or not path.is_file():
            continue
        if path.suffix in (".pyc",):
            continue
        yield rel.as_posix(), path


def tree_hash(base, label="", skip_dirs=frozenset({"__pycache__"})) -> str:
    h = hashlib.sha256()
    for rel, path in _files(Path(base), skip_dirs):
        h.update(f"{label}{rel}\0".encode())
        h.update(hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()


def task_hash(task_dir) -> str:
    return tree_hash(task_dir)


def evaluator_hash(taskkit_dir) -> str:
    """sha256 over v3/eval and v3/schema sources and the taskkit in use."""
    h = hashlib.sha256()
    for label, base in (("eval/", ROOT / "v3" / "eval"), ("schema/", ROOT / "v3" / "schema"),
                        ("taskkit/", Path(taskkit_dir))):
        h.update(tree_hash(base, label, SKIP_DIRS).encode())
    return h.hexdigest()


def text_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()
