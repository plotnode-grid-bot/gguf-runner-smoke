# GGUF runner smoke

One model per GitHub-hosted job. Each job downloads a prebuilt llama.cpp CPU binary (b12904), one Q4_K_M GGUF, and asks the model to fix a one-line Rust off-by-one.

The repository is **public on purpose**. Standard `ubuntu-latest` is 4 vCPU / 16 GB on a public repo and only 2 vCPU / 8 GB on a private one. Disk is 14 GB either way, so models are never loaded together.

This is a fit-and-smoke test, not a benchmark. A job passes when the model loads and writes a completion. `fixed: true` means the completion contains `1..=n` (or `1..n + 1`).

## Waves

| Wave | Models | Why |
| --- | --- | --- |
| light | Phi-4-mini, Qwen3.5-4B, Gemma 4 E2B | ~2.5–3.1 GB files. First proof the runner, binary, and download path work. |
| rest | Qwen2.5-Coder-7B, Gemma 4 E4B, Granite 4.2 8B, Ornith-1.5-9B, Qwen3.5-9B | ~4.7–6.2 GB. Same check, tighter disk. |
| all | both | Eight separate runners. |

Actions → GGUF smoke → Run workflow.

Each job writes `results/<id>/summary.json` with peak RSS, wall time, and whether the fix showed up. Artifacts are uploaded even when the job fails.
