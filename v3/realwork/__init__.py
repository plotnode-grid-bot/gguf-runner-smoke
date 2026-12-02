"""Real-work jobs: mutant killers on a real Rust target.

The older scripts here (accept.py, extract_tasks.py, classify.py) import each
other as flat modules. Putting this directory on sys.path lets them work both
as scripts and as parts of the v3.realwork package.
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.append(_HERE)
