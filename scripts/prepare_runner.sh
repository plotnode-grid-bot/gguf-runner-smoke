#!/usr/bin/env bash
# Download llama.cpp b12904 and one GGUF. Safe to re-run.
set -euo pipefail
MODEL_ID="${1:?model id}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

python3 - "$MODEL_ID" << 'PY'
import json, os, sys
mid = sys.argv[1]
models = json.load(open("models.json"))
pool = json.load(open("pool.json")) if os.path.exists("pool.json") else []
found = [x for x in list(models) + list(pool) if x["id"] == mid]
if len(found) != 1:
    raise SystemExit(f"model {mid} not in models.json or pool.json")
m = found[0]
open("/tmp/model.env", "w").write(
    "REPO={repo}\nFILE={file}\n".format(repo=m["repo"], file=m["file"])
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
chmod +x llama-bin/llama-cli llama-bin/llama-bench

mkdir -p models
if [[ ! -s "models/${FILE}" ]]; then
  echo "downloading ${REPO}/${FILE}"
  curl -fL --retry 5 --retry-delay 5 \
    -o "models/${FILE}" \
    "https://huggingface.co/${REPO}/resolve/main/${FILE}?download=true"
fi
ls -lh "models/${FILE}"
