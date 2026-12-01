#!/usr/bin/env bash
# One model, one runner. Downloads llama.cpp CPU + one GGUF, runs a short Rust fix.
set -u
MODEL_ID="${1:?model id}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
mkdir -p "results/${MODEL_ID}"

python3 - "$MODEL_ID" << 'PY'
import json, sys
mid = sys.argv[1]
models = json.load(open("models.json"))
m = next(x for x in models if x["id"] == mid)
open("/tmp/model.env", "w").write(
    "REPO={repo}\nFILE={file}\n".format(**m)
)
PY
# shellcheck disable=SC1091
set -a
source /tmp/model.env
set +a

{
  echo "=== machine ==="
  echo "nproc=$(nproc)"
  awk '/MemTotal|MemAvailable|MemFree/' /proc/meminfo
  df -h /
  uname -a
} | tee "results/${MODEL_ID}/machine.txt"

# The image already fills a lot of the disk.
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
df -h / | tee -a "results/${MODEL_ID}/machine.txt"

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
export LD_LIBRARY_PATH="${PWD}/llama-bin${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
chmod +x llama-bin/llama-cli

mkdir -p models
echo "downloading ${REPO}/${FILE}"
curl -fL --retry 5 --retry-delay 5 \
  -o "models/${FILE}" \
  "https://huggingface.co/${REPO}/resolve/main/${FILE}?download=true"
ls -lh "models/${FILE}" | tee "results/${MODEL_ID}/filesize.txt"

set +e
timeout 25m /usr/bin/time -v -o "results/${MODEL_ID}/time.txt" \
  llama-bin/llama-cli \
    -m "models/${FILE}" \
    -ngl 0 \
    -t "$(nproc)" \
    -c 2048 \
    -n 192 \
    --temp 0.2 \
    --seed 1 \
    --perf \
    --reasoning off \
    --single-turn \
    --simple-io \
    --no-display-prompt \
    -sysf prompts/system.txt \
    -f prompts/rust-fix.txt \
    < /dev/null \
    > "results/${MODEL_ID}/completion.txt" \
    2> "results/${MODEL_ID}/stderr.txt"
RUN_STATUS=$?
set -e
echo "llama exit ${RUN_STATUS}" | tee "results/${MODEL_ID}/exit.txt"

set +e
python3 scripts/score.py "${MODEL_ID}"
SCORE_STATUS=$?
set -e
if [[ -n "${GITHUB_STEP_SUMMARY:-}" && -f /tmp/step-summary.md ]]; then
  cat /tmp/step-summary.md >> "${GITHUB_STEP_SUMMARY}"
fi
# Prefer the scorer: a timeout or non-zero llama still fails if there is no completion.
exit "${SCORE_STATUS}"
