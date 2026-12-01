#!/usr/bin/env bash
# One model votes on every blinded ballot in ./ballots.
set -euo pipefail
MODEL_ID="${1:?model id}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
bash scripts/prepare_runner.sh "$MODEL_ID"
export LD_LIBRARY_PATH="${PWD}/llama-bin${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
python3 scripts/cast_votes.py "$MODEL_ID"
