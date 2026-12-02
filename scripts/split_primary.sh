#!/usr/bin/env bash
# Download one GGUF and drive the workers. Local CPU is not given the weights.
# The primary joins the same tailnet as the workers and talks to each
# ggml-rpc-server directly on its tailnet IPv4, port 50052.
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
  git fetch origin split-live >/dev/null 2>&1 || true
  if git checkout -B split-live origin/split-live >/dev/null 2>&1; then
    mkdir -p .split
    date -u +%Y-%m-%dT%H:%M:%SZ > .split/done
    git add .split/done
    git config user.name "github-actions[bot]"
    git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
    git commit -m "split done" || true
    git pull --rebase origin split-live || true
    git push origin HEAD:split-live || true
  fi
  # Release the ephemeral node after the workers are told to stop.
  bash scripts/tailscale_up.sh down || true
}
trap cleanup EXIT

bash scripts/tailscale_up.sh up primary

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

LLAMA_RPC="$(tr -d '[:space:]' < /tmp/split-endpoints.txt)"
IFS=',' read -r -a ENDS <<< "$LLAMA_RPC"
if [[ "${#ENDS[@]}" != "$SHARDS" ]]; then
  echo "expected ${SHARDS} endpoints, got ${#ENDS[@]}" >&2
  exit 1
fi
# Every endpoint must be a tailnet address on the RPC port, and must answer
# before llama.cpp starts. A dead endpoint is a transport failure, not a score.
for end in "${ENDS[@]}"; do
  if [[ ! "$end" =~ ^100\.[0-9]+\.[0-9]+\.[0-9]+:50052$ ]]; then
    echo "endpoint is not a tailnet address on 50052: ${end}" >&2
    exit 1
  fi
done
for end in "${ENDS[@]}"; do
  host="${end%:*}"
  port="${end##*:}"
  ok=0
  for _ in $(seq 1 60); do
    if timeout 3 bash -c "exec 3<>/dev/tcp/${host}/${port}" 2>/dev/null; then
      ok=1
      break
    fi
    sleep 2
  done
  if [[ "$ok" != "1" ]]; then
    echo "cannot reach rpc worker ${end} over the tailnet" >&2
    sudo tailscale status 2>&1 | sed 's/^/ts: /' >&2 || true
    exit 1
  fi
  echo "rpc worker reachable: ${end}"
done
export LLAMA_RPC
echo "LLAMA_RPC=${LLAMA_RPC}"

export TASK_TIMEOUT="${TASK_TIMEOUT:-20m}"
export ARENA_SUITE="${ARENA_SUITE:-rung2}"
bash scripts/arena.sh "$MODEL_ID"

# Fail closed. A transport failure is not a model score. Check the live
# per-task files, not any *.stderr.txt copy. No files at all is also a failure.
shopt -s nullglob
STDERR_FILES=("results/${MODEL_ID}"/*/stderr.txt)
shopt -u nullglob
if [[ "${#STDERR_FILES[@]}" -eq 0 ]]; then
  echo "no results/${MODEL_ID}/*/stderr.txt to check. Not a model score." >&2
  exit 1
fi
if grep -nE "Failed to connect|Remote RPC server crashed|send failed" "${STDERR_FILES[@]}"; then
  echo "split transport failed. Not a model score." >&2
  exit 1
fi
