#!/usr/bin/env bash
# Join this runner to the tailnet as an ephemeral tag:ci node.
#
#   TS_AUTHKEY=... bash scripts/tailscale_up.sh up slot-0|slot-1|...|primary
#   bash scripts/tailscale_up.sh down
#
# `up` writes the node's tailnet IPv4 to /tmp/tailscale.ip and prints it.
# `down` logs the node out so the ephemeral device is released. It is safe to
# call more than once and needs no key. This script never ends the job, so the
# logout is NOT a trap here: split_worker.sh and split_primary.sh call `down`
# from their own EXIT traps, and the workflow runs it again in an always() step.
#
# The key is read from the environment and is never echoed. No `set -x`.
set -euo pipefail
set +x

ts() { sudo tailscale "$@"; }

install_tailscale() {
  if ! command -v tailscale >/dev/null 2>&1; then
    curl -fsSL https://tailscale.com/install.sh | sudo sh
  fi
  # The package normally starts tailscaled under systemd. If it did not (or
  # there is no systemd), run the daemon by hand with in-memory state.
  local i
  for i in $(seq 1 10); do
    if sudo tailscale status >/dev/null 2>&1 || sudo tailscale status 2>&1 | grep -qiE "logged out|needs login|NeedsLogin"; then
      return 0
    fi
    if [[ "$i" == "2" ]]; then
      sudo systemctl start tailscaled >/dev/null 2>&1 || true
    fi
    if [[ "$i" == "4" ]] && ! pgrep -x tailscaled >/dev/null 2>&1; then
      sudo sh -c 'nohup tailscaled --state=mem: > /tmp/tailscaled.log 2>&1 &'
    fi
    sleep 1
  done
  echo "tailscaled did not come up" >&2
  return 1
}

up() {
  local role="${1:?role: slot-N or primary}"
  if [[ ! "$role" =~ ^(slot-[0-3]|primary)$ ]]; then
    echo "bad role: $role" >&2
    return 1
  fi
  if [[ -z "${TS_AUTHKEY:-}" ]]; then
    echo "TS_AUTHKEY is not set. Add it as a repo Actions secret." >&2
    return 1
  fi
  local run_id="${GITHUB_RUN_ID:-local}"
  local host="gguf-${run_id}-${role}"

  install_tailscale
  # --accept-dns=false: leave the runner's resolver alone.
  ts up \
    --auth-key="$TS_AUTHKEY" \
    --advertise-tags=tag:ci \
    --hostname="$host" \
    --accept-dns=false \
    --reset \
    --timeout=30s

  local ip
  ip="$(ts ip -4 | head -n1 | tr -d '[:space:]')"
  if [[ ! "$ip" =~ ^100\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "tailscale ip -4 is not a 100.x address: '${ip}'" >&2
    return 1
  fi
  printf '%s\n' "$ip" > /tmp/tailscale.ip
  echo "tailscale node ${host} ip ${ip}"
}

down() {
  if command -v tailscale >/dev/null 2>&1; then
    sudo tailscale logout >/dev/null 2>&1 || true
    echo "tailscale logout done"
  fi
  return 0
}

case "${1:-}" in
  up)
    shift
    if ! up "$@"; then
      down
      exit 1
    fi
    ;;
  down) down ;;
  *) echo "usage: tailscale_up.sh up ROLE | down" >&2; exit 2 ;;
esac
