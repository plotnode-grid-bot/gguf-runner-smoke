#!/usr/bin/env bash
# Download llama.cpp (pinned by sha256 in pins.json) and one GGUF. Safe to re-run.
# Writes /tmp/model.env, /tmp/model.meta.json and /tmp/disk.txt.
set -euo pipefail
MODEL_ID="${1:?model id or --llama-only}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

# The tarball for this machine (x86_64 or aarch64), pinned in pins.json.
LLAMA_URL="$(python3 scripts/fetch_assets.py llama-url)"

fetch_llama() {
  if [[ ! -x llama-bin/llama-cli ]]; then
    curl -fL --retry 5 --retry-delay 2 -o /tmp/llama.tgz "$LLAMA_URL"
    python3 scripts/fetch_assets.py llama-check /tmp/llama.tgz
    rm -rf /tmp/llama-extract
    mkdir -p /tmp/llama-extract
    tar --no-same-owner -xzf /tmp/llama.tgz -C /tmp/llama-extract
    rm -rf llama-bin
    mv /tmp/llama-extract/llama-b12904 llama-bin
    rm -f /tmp/llama.tgz
  fi
  chmod +x llama-bin/llama-cli llama-bin/llama-bench llama-bin/ggml-rpc-server llama-bin/llama-server
}

if [[ "$MODEL_ID" == "--llama-only" ]]; then
  fetch_llama
  exit 0
fi

python3 scripts/fetch_assets.py plan "$MODEL_ID"

# shellcheck disable=SC1091
set -a
source /tmp/model.env
set +a

# Record the disk the job started with. Nothing is deleted.
{
  echo "df -BG --output=avail,size,target / /mnt"
  df -BG --output=avail,size,target / /mnt 2>/dev/null || true
} | tee /tmp/disk.txt

if [[ ! -x llama-bin/llama-cli ]]; then
  fetch_llama
fi

mkdir -p models
url="https://huggingface.co/${REPO}/resolve/${REVISION}/${FILE}?download=true"
HEAD_HDRS=/tmp/model.head.txt
GET_HDRS=/tmp/model.get.txt
rm -f "$HEAD_HDRS" "$GET_HDRS"
if [[ ! -s "models/${FILE}" ]]; then
  echo "downloading ${REPO}/${FILE} at ${REVISION}"
  probed=0
  for attempt in 1 2 3 4 5; do
    if curl -fsIL -D "$HEAD_HDRS" -o /dev/null "$url"; then
      probed=1
      break
    fi
    echo "size probe failed (try ${attempt} of 5)" >&2
    sleep $((attempt * 2))
  done
  if [[ "$probed" != "1" ]]; then
    echo "could not probe ${url}" >&2
    exit 1
  fi
  # Default cap is 11 GiB. Set MAX_GGUF_BYTES to change it. A split model is stored
  # on the primary and executed on the workers, so the cap does not apply.
  python3 scripts/fetch_assets.py probe "$HEAD_HDRS" "${SPLIT:-0}"
  if ! curl -fL --retry 5 --retry-delay 5 -D "$GET_HDRS" -o "models/${FILE}" "$url"; then
    rm -f "models/${FILE}"
    echo "download failed for ${url}" >&2
    exit 1
  fi
fi
python3 scripts/fetch_assets.py finish "models/${FILE}" "$HEAD_HDRS" "$GET_HDRS" "$REVISION" "${EXPECT_SHA256:-}"
ls -lh "models/${FILE}"
