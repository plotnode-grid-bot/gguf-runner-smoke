#!/usr/bin/env bash
# Fetch llama.cpp b12904 (x64 or arm64) and one GGUF for the lab.
#   lab/fetch.sh <x64|arm64> <model-id>
#   lab/fetch.sh <x64|arm64> --hf <repo> <file>
# Writes /tmp/lab-model.env with MODEL_PATH=... on success.
# The size cap in scripts/prepare_runner.sh does not apply to --hf.
set -euo pipefail
ARCH="${1:?arch: x64 or arm64}"
shift
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
RELEASE="b12904"

free_disk() {
  sudo rm -rf /usr/share/dotnet /usr/local/lib/android /opt/ghc /opt/hostedtoolcache/CodeQL \
    /usr/local/share/boost /usr/share/swift /usr/local/.ghcup || true
  sudo apt-get clean || true
}

fetch_llama() {
  if [[ -x llama-bin/llama-cli ]]; then
    return 0
  fi
  local asset="llama-${RELEASE}-bin-ubuntu-${ARCH}.tar.gz"
  curl -fL --retry 5 --retry-delay 2 -o /tmp/llama.tgz \
    "https://github.com/ggml-org/llama.cpp/releases/download/${RELEASE}/${asset}"
  rm -rf /tmp/llama-extract
  mkdir -p /tmp/llama-extract
  tar --no-same-owner -xzf /tmp/llama.tgz -C /tmp/llama-extract
  rm -rf llama-bin
  mv "/tmp/llama-extract/llama-${RELEASE}" llama-bin
  rm -f /tmp/llama.tgz
  chmod +x llama-bin/llama-* llama-bin/ggml-rpc-server 2>/dev/null || true
}

# Download one file from Hugging Face, no size cap. Public repos only.
hf_get() {
  local repo="$1" file="$2"
  mkdir -p "models/$(dirname "$file")"
  if [[ -s "models/${file}" ]]; then
    return 0
  fi
  curl -fL --retry 5 --retry-delay 5 -o "models/${file}" \
    "https://huggingface.co/${repo}/resolve/main/${file}?download=true"
}

# A split GGUF needs every part next to the first one.
hf_get_all_parts() {
  local repo="$1" file="$2"
  python3 - "$file" << 'PY' | while read -r part; do hf_get "$repo" "$part"; done
import sys
sys.path.insert(0, "lab")
import lab_parsers
print("\n".join(lab_parsers.split_parts(sys.argv[1])))
PY
}

if [[ "${1:-}" == "--hf" ]]; then
  REPO="${2:?hf repo}"
  FILE="${3:?hf file}"
  free_disk
  fetch_llama
  hf_get_all_parts "$REPO" "$FILE"
  echo "MODEL_PATH=models/${FILE}" > /tmp/lab-model.env
  ls -lh "models/${FILE}"
  exit 0
fi

MODEL_ID="${1:?model id}"
if [[ "$ARCH" == "x64" ]]; then
  # The shared script fetches the x64 build and applies the 8 GiB cap.
  bash scripts/prepare_runner.sh "$MODEL_ID"
  # shellcheck disable=SC1091
  source /tmp/model.env
  echo "MODEL_PATH=models/${FILE}" > /tmp/lab-model.env
else
  eval "$(python3 lab/lab_run.py resolve "$MODEL_ID" | sed 's/^/L_/')"
  free_disk
  fetch_llama
  hf_get "$L_REPO" "$L_FILE"
  echo "MODEL_PATH=models/${L_FILE}" > /tmp/lab-model.env
  ls -lh "models/${L_FILE}"
fi
