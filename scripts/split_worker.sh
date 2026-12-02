#!/usr/bin/env bash
# One RPC worker. The model file stays on the primary. This machine holds a slice.
set -euo pipefail
SLOT="${1:?slot}"
if [[ ! "$SLOT" =~ ^[0-3]$ ]]; then
  echo "bad slot" >&2
  exit 1
fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if [[ "${#SPLIT_TOKEN}" -lt 16 || "$SPLIT_TOKEN" == *$'\n'* ]]; then
  echo "SPLIT_TOKEN missing" >&2
  exit 1
fi
echo "::add-mask::${SPLIT_TOKEN}"
bash scripts/prepare_runner.sh --llama-only
chmod +x llama-bin/ggml-rpc-server llama-bin/llama-cli

export LD_LIBRARY_PATH="${PWD}/llama-bin${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
llama-bin/ggml-rpc-server -H 127.0.0.1 -p 50052 -t "$(nproc)" > /tmp/rpc-server.log 2>&1 &
echo $! > /tmp/rpc-server.pid
python3 scripts/rpc_gate.py server 127.0.0.1:15052 127.0.0.1:50052 > /tmp/rpc-gate.log 2>&1 &
echo $! > /tmp/rpc-gate.pid
sleep 0.5
if ! kill -0 "$(cat /tmp/rpc-gate.pid)"; then
  echo "rpc gate exited before the tunnel opened" >&2
  cat /tmp/rpc-gate.log >&2
  exit 1
fi

# bore.pub:7835 is that service's control port. A failed connect logs that
# address, and the old parser published it. Pinggy's free TCP forward is a
# real public port, over SSH on 443, with no account.
ssh -p 443 \
  -o StrictHostKeyChecking=no \
  -o UserKnownHostsFile=/dev/null \
  -o ServerAliveInterval=30 \
  -o ExitOnForwardFailure=yes \
  -T \
  -R "0:127.0.0.1:15052" \
  tcp@a.pinggy.io > /tmp/tunnel.log 2>&1 &
echo $! > /tmp/tunnel.pid

python3 scripts/split_rendezvous.py parse-tcp /tmp/tunnel.log | tee /tmp/bore.addr
if ! kill -0 "$(cat /tmp/tunnel.pid)"; then
  echo "tunnel exited" >&2
  cat /tmp/tunnel.log >&2
  exit 1
fi
ADDR="$(cat /tmp/bore.addr)"
HOST="${ADDR%:*}"
PORT="${ADDR##*:}"

git fetch origin split-live
git checkout -B split-live origin/split-live
python3 scripts/split_rendezvous.py write-slot "$ROOT" "$SLOT" "$HOST" "$PORT"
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
