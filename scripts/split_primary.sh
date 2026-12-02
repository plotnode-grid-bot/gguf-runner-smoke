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
if [[ "${#SPLIT_TOKEN}" -lt 16 || "$SPLIT_TOKEN" == *$'\n'* ]]; then
  echo "SPLIT_TOKEN missing" >&2
  exit 1
fi
echo "::add-mask::${SPLIT_TOKEN}"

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
import os
import pathlib
import socket
import subprocess
import time

text = open("/tmp/split-endpoints.txt", encoding="utf-8").read().strip()
ends = [item for item in text.split(",") if item]
procs = []
locals_ = []
for index, remote in enumerate(ends):
    port = 17000 + index
    log = open(f"/tmp/rpc-client-{index}.log", "w")
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    proc = subprocess.Popen(
        ["python3", "scripts/rpc_gate.py", "client", f"127.0.0.1:{port}", remote],
        stdout=log,
        stderr=subprocess.STDOUT,
        env=env,
    )
    procs.append((index, port, proc))
    locals_.append(f"127.0.0.1:{port}")


def wait_ready(index, port, proc):
    log_path = pathlib.Path(f"/tmp/rpc-client-{index}.log")
    held = None
    deadline = time.time() + 90
    while time.time() < deadline:
        if proc.poll() is not None:
            break
        if log_path.exists() and "gate ready" in log_path.read_text(errors="replace"):
            if held is not None:
                held.close()
            return True
        if held is not None:
            held.settimeout(0.2)
            try:
                data = held.recv(16)
            except socket.timeout:
                data = None
            except OSError:
                data = b""
            if data == b"":
                held.close()
                held = None
                continue
        if held is None:
            try:
                held = socket.create_connection(("127.0.0.1", port), timeout=5)
            except OSError:
                time.sleep(0.5)
                continue
        time.sleep(0.2)
    if held is not None:
        held.close()
    return False


for index, port, proc in procs:
    if not wait_ready(index, port, proc):
        print(f"rpc client {index} on 127.0.0.1:{port} never reached the worker", flush=True)
        log_path = pathlib.Path(f"/tmp/rpc-client-{index}.log")
        if log_path.exists():
            print(log_path.read_text()[-2000:], flush=True)
        raise SystemExit(1)
pathlib.Path("/tmp/llama.rpc").write_text(",".join(locals_))
print("local rpc", ",".join(locals_), flush=True)
PY

export LLAMA_RPC="$(cat /tmp/llama.rpc)"
export TASK_TIMEOUT="${TASK_TIMEOUT:-20m}"
export ARENA_SUITE="${ARENA_SUITE:-rung2}"
bash scripts/arena.sh "$MODEL_ID"
if grep -n "Failed to connect" results/${MODEL_ID}/*/*.stderr.txt; then
  echo "llama.cpp did not reach the workers. It would grade on one machine. Not a split score." >&2
  exit 1
fi
