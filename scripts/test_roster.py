#!/usr/bin/env python3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from roster import apply_swap, better, pick_slot  # noqa: E402


def row(id, tasks, tests, tps=None):
    return {"id": id, "tasks_passed": tasks, "tests_passed": tests, "gen_tps": tps}


def main():
    assert better(row("c", 4, 20), row("i", 5, 32)) == (False, "fewer tasks passed")
    assert better(row("c", 5, 30), row("i", 5, 32))[0] is False
    assert better(row("c", 5, 32, 10), row("i", 5, 32, 9))[0] is True
    assert better(row("c", 5, 32, 9.2), row("i", 5, 32, 9))[0] is False
    assert better(row("c", 5, 32, None), row("i", 5, 32, 9))[0] is False
    assert pick_slot([
        row("b", 5, 32, 8),
        row("a", 5, 32, 3),
        row("c", 4, 10, 100),
    ]) == "c"
    assert pick_slot([row("b", 5, 32, 8), row("a", 5, 32, 3)]) == "a"
    models = [{
        "id": "a", "wave": "light", "family": "a", "license": "MIT",
        "repo": "o/a", "file": "a.gguf",
    }]
    pool = [{
        "id": "z", "wave": "rest", "family": "z", "license": "Apache-2.0",
        "repo": "o/z", "file": "z.gguf",
    }]
    models, pool = apply_swap(models, pool, "a", "z")
    assert models[0]["id"] == "z"
    assert pool[0]["id"] == "a"
    print("roster ok")


if __name__ == "__main__":
    main()
