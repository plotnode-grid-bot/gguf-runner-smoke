#!/usr/bin/env bash
# One RPC worker. The model file stays on the primary. This machine holds a slice.
# The pipe between runners is Tailscale: ggml-rpc-server listens on this node's
# tailnet IPv4 only, port 50052. The tailnet ACL (tag:ci -> tag:ci:50052) is the
# access control. There is no public tunnel and no token gate on this path.
set -euo pipefail
SLOT="${1:?slot}"
if [[ ! "$SLOT" =~ ^[0-3]$ ]]; then
  echo "bad slot" >&2
  exit 1
fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

# Release the ephemeral node when this job ends, however it ends.
trap 'bash scripts/tailscale_up.sh down || true' EXIT

bash scripts/tailscale_up.sh up "slot-${SLOT}"
TS_IP="$(cat /tmp/tailscale.ip)"
if [[ ! "$TS_IP" =~ ^100\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "no tailnet address" >&2
  exit 1
fi
PORT=50052

bash scripts/prepare_runner.sh --llama-only
chmod +x llama-bin/ggml-rpc-server llama-bin/llama-cli

export LD_LIBRARY_PATH="${PWD}/llama-bin${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
# Tailnet address only. Not 127.0.0.1 and not 0.0.0.0.
llama-bin/ggml-rpc-server -H "$TS_IP" -p "$PORT" -t "$(nproc)" > /tmp/rpc-server.log 2>&1 &
echo $! > /tmp/rpc-server.pid

up=0
for _ in $(seq 1 60); do
  if ! kill -0 "$(cat /tmp/rpc-server.pid)" 2>/dev/null; then
    echo "ggml-rpc-server exited" >&2
    cat /tmp/rpc-server.log >&2 || true
    exit 1
  fi
  # Look at the listen table instead of connecting, so the server sees no probe.
  if ss -ltn 2>/dev/null | awk '{print $4}' | grep -qx "${TS_IP}:${PORT}"; then
    up=1
    break
  fi
  sleep 1
done
if [[ "$up" != "1" ]]; then
  echo "ggml-rpc-server is not listening on ${TS_IP}:${PORT}" >&2
  cat /tmp/rpc-server.log >&2 || true
  exit 1
fi
echo "rpc server listening on ${TS_IP}:${PORT}"

git fetch origin split-live
git checkout -B split-live origin/split-live
python3 scripts/split_rendezvous.py write-slot "$ROOT" "$SLOT" "$TS_IP" "$PORT"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for attempt in 1 2 3 4 5 6 7 8; do
  git rebase --abort >/dev/null 2>&1 || true
  git add .split
  git commit -m "split slot ${SLOT}" || true
  if git pull --rebase origin split-live && git push origin HEAD:split-live; then
    break
  fi
  if [[ "$attempt" == "8" ]]; then
    echo "could not publish slot ${SLOT}" >&2
    exit 1
  fi
  sleep "$attempt"
done

# Stay up until the primary writes .split/done, or 100 minutes.
deadline=$((SECONDS + 6000))
while [[ "$SECONDS" -lt "$deadline" ]]; do
  git fetch origin split-live >/dev/null 2>&1 || true
  if git cat-file -e origin/split-live:.split/done 2>/dev/null; then
    exit 0
  fi
  sleep 10
done
echo "primary never finished" >&2
exit 1
