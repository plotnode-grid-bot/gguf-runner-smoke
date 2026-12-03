#!/usr/bin/env python3
"""Check the inputs of a QUORRA run and write job outputs. No model is run."""
import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from v3.gen import plan as GP  # noqa: E402
from v3.jobs.quorra.corpus import Corpus  # noqa: E402

CORPORA = Path(__file__).resolve().parent / "corpora"


def check(models, corpus, samples, runner):
    ms = list(dict.fromkeys(GP.split(models)))
    known = GP.known_models()
    bad = [m for m in ms if m not in known]
    if not ms or bad:
        raise SystemExit(f"unknown models: {', '.join(bad) or '(none given)'}")
    if len(ms) > 16:
        raise SystemExit("at most 16 models per run")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,40}", corpus) or not (CORPORA / corpus).is_dir():
        raise SystemExit(f"unknown corpus {corpus!r}; have {sorted(p.name for p in CORPORA.iterdir() if p.is_dir())}")
    c = Corpus(CORPORA / corpus)
    k = int(samples)
    if not 1 <= k <= 8:
        raise SystemExit("samples must be 1 to 8")
    if runner not in GP.RUNNERS:
        raise SystemExit(f"runner must be one of {sorted(GP.RUNNERS)}")
    return {"models": ms, "corpus": corpus, "samples": k, "runner_label": GP.RUNNERS[runner],
            "scenarios": len(c.ids)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--models", required=True)
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--samples", required=True)
    ap.add_argument("--runner", required=True)
    ap.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT"))
    a = ap.parse_args(argv)
    p = check(a.models, a.corpus, a.samples, a.runner)
    lines = [f"models={json.dumps(p['models'])}", f"corpus={p['corpus']}", f"samples={p['samples']}",
             f"runner_label={p['runner_label']}"]
    if a.github_output:
        with open(a.github_output, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    print(json.dumps(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
