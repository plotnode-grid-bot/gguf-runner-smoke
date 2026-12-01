#!/usr/bin/env bash
# One model, every arena task, one GGUF download.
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

mapfile -t TASKS < <(python3 -c 'import json; print("\n".join(t["id"] for t in json.load(open("tasks/catalog.json"))))')

for task in "${TASKS[@]}"; do
  td="results/${MODEL_ID}/${task}"
  mkdir -p "$td"
  echo "=== ${MODEL_ID} ${task} ==="
  set +e
  timeout 8m /usr/bin/time -v -o "${td}/time.txt" \
    llama-bin/llama-cli \
      -m "models/${FILE}" \
      -ngl 0 \
      -t "$(nproc)" \
      -c 2048 \
      -n 512 \
      --temp 0 \
      --seed 1 \
      --reasoning off \
      --single-turn \
      --simple-io \
      --no-display-prompt \
      -sysf prompts/system-arena.txt \
      -f "tasks/prompts/${task}.txt" \
      < /dev/null \
      > "${td}/completion.txt" \
      2> "${td}/stderr.txt"
  echo "$?" > "${td}/exit.txt"
  set -e
  python3 scripts/grade_task.py "$MODEL_ID" "$task"
done

python3 scripts/job_summary.py "$MODEL_ID"
