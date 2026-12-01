#!/usr/bin/env bash
# Download one GGUF and drive the workers. Local CPU is not given the weights.
set -euo pipefail
MODEL_ID="${1:?model id}"
SHARDS="${2:?shards}"
if [[ ! "$MODEL_ID" =~ ^[a-z0-9][a-z0-9.-]{0,63}$ ]]; then
  echo "bad model id" >&2
  exit 1
fi
if [[ ! "$SHARDS" =~ ^[234]$ ]]; then
  echo "shards must be 2, 3, or 4" >&2
  exit 1
fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

cleanup() {
  git fetch origin split-live >/dev/null 2>&1 || return 0
  git checkout -B split-live origin/split-live || return 0
  mkdir -p .split
  date -u +%Y-%m-%dT%H:%M:%SZ > .split/done
  git add .split/done
  git config user.name "github-actions[bot]"
  git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
  git commit -m "split done" || true
  git pull --rebase origin split-live || true
  git push origin HEAD:split-live || true
}
trap cleanup EXIT

deadline=$((SECONDS + 720))
while [[ "$SECONDS" -lt "$deadline" ]]; do
  git fetch origin split-live
  git checkout -B split-live origin/split-live
  if python3 scripts/split_rendezvous.py endpoints "$ROOT" "$SHARDS" > /tmp/split-endpoints.txt 2>/dev/null; then
    break
  fi
  sleep 10
done
if [[ ! -s /tmp/split-endpoints.txt ]]; then
  echo "workers did not publish ${SHARDS} endpoints" >&2
  exit 1
fi

python3 - << 'PY'
import subprocess
text = open("/tmp/split-endpoints.txt", encoding="utf-8").read().strip()
ends = [item for item in text.split(",") if item]
locals_ = []
for index, remote in enumerate(ends):
    port = 17000 + index
    subprocess.Popen(
        ["python3", "scripts/rpc_gate.py", "client", f"127.0.0.1:{port}", remote],
        stdout=open(f"/tmp/rpc-client-{index}.log", "w"),
        stderr=subprocess.STDOUT,
    )
    locals_.append(f"127.0.0.1:{port}")
open("/tmp/llama.rpc", "w").write(",".join(locals_))
print("local rpc", ",".join(locals_))
PY
sleep 1

export LLAMA_RPC="$(cat /tmp/llama.rpc)"
export TASK_TIMEOUT="${TASK_TIMEOUT:-20m}"
export ARENA_SUITE="${ARENA_SUITE:-rung2}"
bash scripts/arena.sh "$MODEL_ID"
