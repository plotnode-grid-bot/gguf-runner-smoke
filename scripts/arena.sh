#!/usr/bin/env bash
# One model, every task in the selected suite, one GGUF download.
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

SUITE="${ARENA_SUITE:-python}"
export ARENA_SUITE="$SUITE"
if [[ "$SUITE" == "rust" || "$SUITE" == "rung2" ]]; then
  CATALOG="tasks/${SUITE}/catalog.json"
  PROMPT_DIR="tasks/${SUITE}/prompts"
  SYS="prompts/system-rust.txt"
  GRADE=(python3 scripts/grade_rust.py)
elif [[ "$SUITE" == "python" ]]; then
  CATALOG="tasks/catalog.json"
  PROMPT_DIR="tasks/prompts"
  SYS="prompts/system-arena.txt"
  GRADE=(python3 scripts/grade_task.py)
else
  echo "unknown suite: $SUITE" >&2
  exit 1
fi

mkdir -p "results/${MODEL_ID}"
python3 - "$MODEL_ID" "$SUITE" << 'PY'
import json, os, pathlib, sys
mid, suite = sys.argv[1], sys.argv[2]
cpu = ""
try:
    for line in open("/proc/cpuinfo", encoding="utf-8", errors="replace"):
        if line.startswith("model name"):
            cpu = line.split(":", 1)[1].strip()
            break
except OSError:
    pass
mem = None
try:
    for line in open("/proc/meminfo", encoding="utf-8", errors="replace"):
        if line.startswith("MemTotal"):
            mem = int(line.split()[1])
            break
except OSError:
    pass
root = pathlib.Path("results") / mid
root.mkdir(parents=True, exist_ok=True)
(root / "machine.json").write_text(json.dumps({
    "nproc": os.cpu_count(),
    "mem_kib": mem,
    "cpu": cpu,
}, indent=2) + "\n")
(root / "protocol.json").write_text(json.dumps({
    "protocol": "arena-v2",
    "suite": suite,
    "ctx": 2048,
    "n_predict": 512,
    "temp": 0,
    "seed": 1,
    "threads": os.cpu_count(),
    "ngl": 99 if os.environ.get("LLAMA_RPC") else 0,
    "perf": True,
    "log_verbosity": 3,
    "cold_start_per_task": True,
    "llama_release": "b12904",
}, indent=2) + "\n")
PY

NGL=0
RPC_ARGS=()
if [[ -n "${LLAMA_RPC:-}" ]]; then
  NGL=99
  RPC_ARGS=(--rpc "$LLAMA_RPC")
fi
TASK_TIMEOUT="${TASK_TIMEOUT:-8m}"

mapfile -t TASKS < <(python3 -c 'import json,sys; print("\n".join(t["id"] for t in json.load(open(sys.argv[1]))))' "$CATALOG")

for task in "${TASKS[@]}"; do
  td="results/${MODEL_ID}/${task}"
  mkdir -p "$td"
  echo "=== ${MODEL_ID} ${task} ==="
  set +e
  timeout "$TASK_TIMEOUT" /usr/bin/time -v -o "${td}/time.txt" \
    llama-bin/llama-cli \
      -m "models/${FILE}" \
      -ngl "$NGL" \
      "${RPC_ARGS[@]}" \
      -t "$(nproc)" \
      -c 2048 \
      -n 512 \
      --temp 0 \
      --seed 1 \
      --perf \
      -lv 3 \
      --log-file "${td}/llama.log" \
      --reasoning off \
      --single-turn \
      --simple-io \
      --no-display-prompt \
      -sysf "$SYS" \
      -f "${PROMPT_DIR}/${task}.txt" \
      < /dev/null \
      > "${td}/completion.txt" \
      2> "${td}/stderr.txt"
  echo "$?" > "${td}/exit.txt"
  set -e
  "${GRADE[@]}" "$MODEL_ID" "$task"
done

python3 scripts/job_summary.py "$MODEL_ID"
