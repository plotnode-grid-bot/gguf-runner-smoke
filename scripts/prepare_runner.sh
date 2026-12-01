#!/usr/bin/env bash
# Download llama.cpp b12904 and one GGUF. Safe to re-run.
set -euo pipefail
MODEL_ID="${1:?model id or --llama-only}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

fetch_llama() {
  if [[ ! -x llama-bin/llama-cli ]]; then
    curl -fL --retry 5 --retry-delay 2 \
      -o /tmp/llama.tgz \
      "https://github.com/ggml-org/llama.cpp/releases/download/b12904/llama-b12904-bin-ubuntu-x64.tar.gz"
    rm -rf /tmp/llama-extract
    mkdir -p /tmp/llama-extract
    tar --no-same-owner -xzf /tmp/llama.tgz -C /tmp/llama-extract
    rm -rf llama-bin
    mv /tmp/llama-extract/llama-b12904 llama-bin
    rm -f /tmp/llama.tgz
  fi
  chmod +x llama-bin/llama-cli llama-bin/llama-bench llama-bin/ggml-rpc-server
}

if [[ "$MODEL_ID" == "--llama-only" ]]; then
  fetch_llama
  exit 0
fi

python3 - "$MODEL_ID" << 'PY'
import json, os, sys
mid = sys.argv[1]
found = []
for name in ("models.json", "pool.json", "candidates.json", "split.json"):
    if not os.path.exists(name):
        continue
    for item in json.load(open(name)):
        if item["id"] == mid:
            found.append(item)
if len(found) != 1:
    raise SystemExit(f"model {mid} matched {len(found)} rows in models.json, pool.json, candidates.json, split.json")
m = found[0]
open("/tmp/model.env", "w").write(
    "REPO={repo}\nFILE={file}\nSPLIT={split}\n".format(
        repo=m["repo"], file=m["file"], split="1" if m.get("split") else "0"
    )
)
PY

# shellcheck disable=SC1091
set -a
source /tmp/model.env
set +a

sudo rm -rf \
  /usr/share/dotnet \
  /usr/local/lib/android \
  /opt/ghc \
  /opt/hostedtoolcache/CodeQL \
  /usr/local/share/boost \
  /usr/share/swift \
  /usr/local/.ghcup \
  || true
sudo apt-get clean || true

if [[ ! -x llama-bin/llama-cli ]]; then
  fetch_llama
fi

mkdir -p models
if [[ ! -s "models/${FILE}" ]]; then
  echo "downloading ${REPO}/${FILE}"
  url="https://huggingface.co/${REPO}/resolve/main/${FILE}?download=true"
  bytes="$(curl -fsIL "$url" | awk 'tolower($1)=="content-length:" {n=$2} END {gsub("\r","",n); print n}')"
  # 8 GiB. A split model is stored on the primary and executed on the workers.
  if [[ "${SPLIT:-0}" != "1" && -n "${bytes}" && "${bytes}" != "0" && "${bytes}" -gt 8589934592 ]]; then
    echo "refusing ${FILE}: ${bytes} bytes is over the 8 GiB single-runner cap" >&2
    exit 1
  fi
  curl -fL --retry 5 --retry-delay 5 \
    -o "models/${FILE}" \
    "$url"
fi
ls -lh "models/${FILE}"
