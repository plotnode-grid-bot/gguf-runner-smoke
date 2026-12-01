#!/usr/bin/env bash
# Speed only. pp512 and tg128, three reps, CPU. Does not grade code.
set -euo pipefail
MODEL_ID="${1:?model id}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
bash scripts/prepare_runner.sh "$MODEL_ID"
# shellcheck disable=SC1091
set -a
source /tmp/model.env
set +a
export LD_LIBRARY_PATH="${PWD}/llama-bin${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
mkdir -p "results/${MODEL_ID}"
/usr/bin/time -v -o "results/${MODEL_ID}/bench-time.txt" \
  llama-bin/llama-bench \
    -m "models/${FILE}" \
    -p 512 \
    -n 128 \
    -r 3 \
    -ngl 0 \
    -t "$(nproc)" \
    --no-warmup \
    -o json \
    > "results/${MODEL_ID}/bench.json"
python3 - "$MODEL_ID" << 'PY'
import json, sys
from pathlib import Path
mid = sys.argv[1]
raw = json.loads(Path(f"results/{mid}/bench.json").read_text())
rows = raw if isinstance(raw, list) else raw.get("samples") or raw.get("results") or [raw]
Path(f"results/{mid}/bench-summary.json").write_text(json.dumps({
    "id": mid,
    "n_prompt": 512,
    "n_gen": 128,
    "repetitions": 3,
    "ngl": 0,
    "samples": rows,
}, indent=2) + "\n")
print(json.dumps({"id": mid, "samples": len(rows)}))
PY
