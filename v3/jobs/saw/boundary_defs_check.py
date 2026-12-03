#!/usr/bin/env python3
"""Exit 0 if the given agent-boundary.json validates, non-zero otherwise. Runs nothing."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from v3.jobs.saw import boundary_defs as B  # noqa: E402
try:
    b = B.load(sys.argv[1])
except B.DefsError as exc:
    print(f"definitions invalid: {exc}", file=sys.stderr); sys.exit(1)
print(f"ok: {len(b.protected_paths)} protected paths, {len(b.mutants)} mutants, user {b.agent_user}")
