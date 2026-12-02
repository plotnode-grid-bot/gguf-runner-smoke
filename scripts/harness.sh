#!/usr/bin/env bash
# One model, the rung2 tasks, one harness protocol. At most one repair turn.
set -euo pipefail
MODEL_ID="${1:?model id}"
PROTOCOL="${ARENA_PROTOCOL:-harness-v1}"
case "$PROTOCOL" in
  harness-v1|harness-v2) ;;
  *)
    echo "unknown harness protocol: $PROTOCOL" >&2
    exit 1
    ;;
esac
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export ARENA_SUITE="$PROTOCOL"
export ARENA_PROTOCOL="$PROTOCOL"
bash scripts/prepare_runner.sh "$MODEL_ID"

# shellcheck disable=SC1091
set -a
source /tmp/model.env
set +a
export LD_LIBRARY_PATH="${PWD}/llama-bin${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

if ! command -v cargo >/dev/null; then
  echo "cargo is required to grade the harness" >&2
  exit 1
fi

mkdir -p "results/${MODEL_ID}"
python3 - "$MODEL_ID" "$PROTOCOL" << 'PY'
import json, os, pathlib, sys
mid, protocol = sys.argv[1], sys.argv[2]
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
    "protocol": protocol,
    "suite": protocol,
    "tasks": "rung2",
    "repair": "one signature-check, hidden tests withheld",
    "scaffold": protocol == "harness-v2",
    "ctx": 2048,
    "n_predict": 512,
    "temp": 0,
    "seed": 1,
    "threads": os.cpu_count(),
    "ngl": 99 if os.environ.get("LLAMA_RPC") else 0,
    "perf": True,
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
SYS="prompts/system-${PROTOCOL}.txt"
TASK_TIMEOUT="${TASK_TIMEOUT:-8m}"

run_llama() {
  local prompt="$1" dest="$2"
  mkdir -p "$dest"
  set +e
  timeout "$TASK_TIMEOUT" /usr/bin/time -v -o "${dest}/time.txt" \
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
      --log-file "${dest}/llama.log" \
      --reasoning off \
      --single-turn \
      --simple-io \
      --no-display-prompt \
      -sysf "$SYS" \
      -f "$prompt" \
      < /dev/null \
      > "${dest}/completion.txt" \
      2> "${dest}/stderr.txt"
  echo "$?" > "${dest}/exit.txt"
  set -e
}

mapfile -t TASKS < <(python3 -c 'import json,sys; print("\n".join(t["id"] for t in json.load(open(sys.argv[1]))))' tasks/rung2/catalog.json)

for task in "${TASKS[@]}"; do
  td="results/${MODEL_ID}/${task}"
  mkdir -p "$td"
  echo "=== ${MODEL_ID} ${PROTOCOL} ${task} ==="
  python3 scripts/harness.py prompt "$PROTOCOL" "$task" > "${td}/user.txt"
  run_llama "${td}/user.txt" "${td}/attempt0"
  python3 scripts/harness.py gate "$PROTOCOL" "$task" "$td"
  if [[ "$(tr -d '[:space:]' < "${td}/needs_repair")" == "1" ]]; then
    echo "=== repair ${task} ==="
    run_llama "${td}/repair-prompt.txt" "${td}/attempt1"
    python3 scripts/harness.py grade "$PROTOCOL" "$MODEL_ID" "$task" "$td" attempt1
  else
    python3 scripts/harness.py grade "$PROTOCOL" "$MODEL_ID" "$task" "$td" attempt0
  fi
done

python3 scripts/job_summary.py "$MODEL_ID"
