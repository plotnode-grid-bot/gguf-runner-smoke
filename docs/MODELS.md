# Models

Status as of 2026-12-02. The registry is `v3/models.json` (schema `v3-models-1`). It is separate from the frozen `models.json` (the eight baseline models) and `pool.json` (38 baseline pool entries). The plan job of `v3-run.yml` takes ids from the registry first, then from the old files. An id found only in the old files gets the registry `defaults` and no pinned revision.

## What a row holds

| Field | Meaning |
| --- | --- |
| `id` | Short name. Used as a job name and in file paths: letters, digits, dot, dash, underscore |
| `family`, `license` | For grouping and for knowing what you may do with the file |
| `repo`, `file` | Hugging Face repo and exact file name. One file per row |
| `revision` | The repo commit the file is pinned to |
| `sha256`, `size_bytes` | Checked after download. A mismatch stops the job |
| `params_total_b`, `params_active_b` | Billions of parameters. They differ for mixture-of-experts models. Read from names and vendor cards, so approximate |
| `settings` | Laid over `defaults`. One level of nested objects is merged |

`revision`, `sha256` and `size_bytes` come from the Hugging Face response headers `x-repo-commit`, `x-linked-etag` and `x-linked-size`. The steps are in [RUNBOOK.md](RUNBOOK.md#add-a-model-to-the-registry).

## Per-model settings

`defaults` and what each setting does:

| Setting | Default | Meaning |
| --- | --- | --- |
| `reasoning` | `template_kwarg`, no value | How thinking is switched off. `template_kwarg` passes `enable_thinking: false` to the chat template. `server_flag` uses `--reasoning off`. `effort` sends a `reasoning_effort` per request, for models that always reason. `system_line` adds a line to the system prompt. `none` does nothing. Every mode except `effort` also passes `--reasoning off` |
| `reasoning_budget` | 0 | The `--reasoning-budget` value. `null` leaves the flag out |
| `sampler` | t0.7, top_p 0.95, top_k 40, min_p 0.05 | For samples 1 and up. Sample 0 is always temperature 0. Repetition, presence, frequency and DRY penalties are always off |
| `extra_stop` | none | The model's own end markers |
| `slots`, `slot_ctx` | 4, 4096 | Server slots and context per slot |
| `n_predict` | 1024 | Token cap per reply |
| `jinja` | false | Pass `--jinja` |
| `prompt_path` | `prefill` | `prefill`, `plain`, `chat` or `raw`. See [../v3/README.md](../v3/README.md) |
| `memory` | 0.5 GiB overhead, 0.05 GiB per 2,048 tokens per slot | Inputs to the memory guard. It estimates peak memory before the server starts and drops from 4 slots to 2 or 1 until it fits under MemTotal minus 1.2 GiB |

## Current entries

Generated from `v3/models.json` on 2026-12-02 (16 models). "Params" is billions. "Thinking" says how the model is handled. Sampler values are temperature, top_p, top_k and min_p. "vendor" means the value follows the vendor's advice for non-thinking use, as noted in the registry. "default" means the vendor gave none that the registry encodes.

| id | family | licence | file | GiB | params (B) | thinking | sampler (samples 1 and up) | path | slots x ctx | n_predict |
| --- | --- | --- | --- | ---: | --- | --- | --- | --- | --- | ---: |
| `deepseek-coder-6.7b` | deepseek-coder | other | `TheBloke/deepseek-coder-6.7B-instruct-GGUF` / `deepseek-coder-6.7b-instruct.Q4_K_M.gguf` | 3.80 | 6.7 | template switch off (default) | t0.7 p0.95 k40 m0.05 (default) | prefill | 4 x 4096 | 1024 |
| `qwen35-4b` | qwen3.5 | Apache-2.0 | `bartowski/Qwen_Qwen3.5-4B-GGUF` / `Qwen_Qwen3.5-4B-Q4_K_M.gguf` | 2.81 | 4 | template switch off (default) | t0.7 p0.8 k20 m0 (vendor) | prefill | 4 x 4096 | 1024 |
| `gemma4-e2b` | gemma4 | Apache-2.0 | `unsloth/gemma-4-E2B-it-GGUF` / `gemma-4-E2B-it-Q4_K_M.gguf` | 2.89 | about 2 active (total not checked) | template switch off (default) | t1 p0.95 k64 m0 (vendor) | prefill | 4 x 4096 | 1024 |
| `qwen3-8b` | qwen3 | Apache-2.0 | `unsloth/Qwen3-8B-GGUF` / `Qwen3-8B-Q4_K_M.gguf` | 4.68 | 8.2 | template switch off (default) | t0.7 p0.8 k20 m0 (vendor) | prefill | 4 x 4096 | 1024 |
| `gemma4-e4b` | gemma4 | Apache-2.0 | `unsloth/gemma-4-E4B-it-GGUF` / `gemma-4-E4B-it-Q4_K_M.gguf` | 4.64 | about 4 active (total not checked) | template switch off (default) | t1 p0.95 k64 m0 (vendor) | prefill | 4 x 4096 | 1024 |
| `granite-4-2-8b` | granite | Apache-2.0 | `ibm-granite/granite-4.2-8b-GGUF` / `granite-4.2-8b-Q4_K_M.gguf` | 4.98 | 8 | template switch off (default) | t0.7 p0.95 k40 m0.05 (default) | prefill | 4 x 4096 | 1024 |
| `ornith-1-5-9b` | ornith | MIT | `ornith-ai/Ornith-1.5-9B-GGUF` / `Ornith-1.5-9B-Q4_K_M.gguf` | 5.38 | 9 | template switch off (default) | t0.7 p0.95 k40 m0.05 (default) | prefill | 4 x 4096 | 1024 |
| `qwen35-9b` | qwen3.5 | Apache-2.0 | `bartowski/Qwen_Qwen3.5-9B-GGUF` / `Qwen_Qwen3.5-9B-Q4_K_M.gguf` | 5.75 | 9 | template switch off (default) | t0.7 p0.8 k20 m0 (vendor) | prefill | 4 x 4096 | 1024 |
| `gpt-oss-20b` | gpt-oss | Apache-2.0 | `unsloth/gpt-oss-20b-GGUF` / `gpt-oss-20b-Q4_K_M.gguf` | 10.83 | 21 total, 3.6 active | always reasons; effort `low` | t1 p1 k0 m0 (vendor) | chat | 4 x 4096 | 3072 |
| `gemma4-26b-a4b` | gemma4 | Apache-2.0 | `unsloth/gemma-4-26B-A4B-it-GGUF` / `gemma-4-26B-A4B-it-UD-Q3_K_M.gguf` | 11.85 | 26 total, 4 active | template switch off (default) | t1 p0.95 k64 m0 (vendor) | prefill | 2 x 4096 | 1024 |
| `gemma4-12b` | gemma4 | Apache-2.0 | `unsloth/gemma-4-12b-it-GGUF` / `gemma-4-12b-it-Q4_K_M.gguf` | 6.63 | 12 | template switch off (default) | t1 p0.95 k64 m0 (vendor) | prefill | 4 x 4096 | 1024 |
| `qwen36-35b-a3b` | qwen3.6 | Apache-2.0 | `unsloth/Qwen3.6-35B-A3B-GGUF` / `Qwen3.6-35B-A3B-UD-IQ2_M.gguf` | 10.73 | 35 total, 3 active | template switch off (default) | t0.7 p0.8 k20 m0 (vendor) | prefill | 4 x 4096 | 1024 |
| `qwen3-coder-30b-a3b` | qwen3-coder | Apache-2.0 | `unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF` / `Qwen3-Coder-30B-A3B-Instruct-UD-IQ3_XXS.gguf` | 11.97 | 30.5 total, 3.3 active | template switch off (default) | t0.7 p0.8 k20 m0 (vendor) | prefill | 2 x 4096 | 1024 |
| `qwen3-coder-reap-25b-a3b` | qwen3-coder | Apache-2.0 | `bartowski/cerebras_Qwen3-Coder-REAP-25B-A3B-GGUF` / `cerebras_Qwen3-Coder-REAP-25B-A3B-Q3_K_XL.gguf` | 11.33 | 25 total, 3 active | template switch off (default) | t0.7 p0.8 k20 m0 (vendor) | prefill | 4 x 4096 | 1024 |
| `gemma4-26b-a4b-iq3` | gemma4 | Apache-2.0 | `unsloth/gemma-4-26B-A4B-it-GGUF` / `gemma-4-26B-A4B-it-UD-IQ3_XXS.gguf` | 10.63 | 26 total, 4 active | template switch off (default) | t1 p0.95 k64 m0 (vendor) | prefill | 2 x 4096 | 1024 |
| `lfm25-24b-a2b` | lfm2.5 | LFM Open License v1.0 | `unsloth/LFM2.5-24B-A2B-GGUF` / `LFM2.5-24B-A2B-UD-Q3_K_XL.gguf` | 10.20 | 24 total, 2.45 active | always reasons; effort `low` | t0.6 p1 k50 m0 (vendor) | chat | 4 x 4096 | 3072 |

Per-model notes are kept in each row's `note` field in the registry (lab run ids, vendor advice, anything unmeasured). Lab numbers for the large models are in [FINDINGS.md](FINDINGS.md).

## Licences

| Licence | Models |
| --- | --- |
| Apache-2.0 | qwen35-4b, qwen35-9b, qwen3-8b, gemma4-e2b, gemma4-e4b, gemma4-12b, gemma4-26b-a4b, gemma4-26b-a4b-iq3, granite-4-2-8b, gpt-oss-20b, qwen36-35b-a3b, qwen3-coder-30b-a3b, qwen3-coder-reap-25b-a3b |
| MIT | ornith-1-5-9b |
| LFM Open License v1.0 (Apache-based; free commercial use under 10M USD annual revenue, per the registry) | lfm25-24b-a2b |
| `other` | deepseek-coder-6.7b. Read the model's own licence before using its output |

Licences are copied from the registry. Check the model card before you rely on one.

## Reasoning models and how each is handled

Most rows switch thinking off with the chat template switch, so the token budget goes to code. Two rows cannot do that.

| Model | Behaviour | Handling | Source |
| --- | --- | --- | --- |
| `gpt-oss-20b` | Always reasons. Harmony format | `reasoning.mode: effort`, value `low`. `reasoning_budget: null`. `prompt_path: chat`, because a prefill is not possible. `jinja: true`. `n_predict: 3072`. The chat endpoint splits the final answer (`raw_completion`) from the reasoning (`reasoning_text`). Extra stops `<|return|>` and `<|call|>` | Registry note; lab runs 46940974099 and 46946039442 |
| `lfm25-24b-a2b` | Always thinks. The template opens a think block and has no off switch | `effort` `low`, `reasoning_budget: 1024`, `prompt_path: chat`, `jinja: true`, `n_predict: 3072`. Sampler 0.6 for samples 1 and up. The vendor suggests temperature 0.1 and a small repetition penalty. This repo keeps penalties off. Kept as the test case for a model whose thinking cannot be turned off | Registry note; lab run 46949314231 |
| `qwen36-35b-a3b` | Thinking is on by default in this family | The default template switch turns it off | Registry note; lab run 46949233146 |
| `qwen35-4b` | Qwen3.5 family | Thinking off through `enable_thinking: false`, confirmed in run 46949047818 | Registry note |

Not reasoning models, per the registry notes: `qwen3-coder-30b-a3b` and `qwen3-coder-reap-25b-a3b`. For the rest, the registry applies the default switch and records no claim either way.

## Memory-limited rows

Three rows hold slots at 2, because their peak is near the machine's 15.6 GiB: `gemma4-26b-a4b`, `gemma4-26b-a4b-iq3` and `qwen3-coder-30b-a3b`. The per-slot context cost for them is a guess until a lab memory run at 2 slots of 4,096 tokens. See the registry notes and [FINDINGS.md](FINDINGS.md).

## Models measured in the lab but not in the registry

| Model | Lab run | Note |
| --- | --- | --- |
| Qwen2.5-Coder 14B Q4_K_M (`Qwen/Qwen2.5-Coder-14B-Instruct-GGUF`) | 46937517580 | Loads on one runner. About 3.4 tok/s |
| Strand-Rust-Coder 14B v1 Q4_K_M (`mradermacher/Strand-Rust-Coder-14B-v1-GGUF`) | 46949334169 | Loads on one runner. About 3.1 tok/s. The planning notes say it is the one model with published Rust gains. That is not checked here |

See [ROADMAP.md](ROADMAP.md) for the shortlist still to test.
