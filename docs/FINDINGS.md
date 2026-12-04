# Findings

Status as of 2026-12-02. Lab runs are under `results/lab/<run id>/`. Tables marked **repo** were built from JSON in the repo. **notes** means the lead's working notes of the same day; the outputs of those runs are not stored in the repo. Section 11 lists what cannot be checked from the repo alone.

Conventions: GiB is 2^30 bytes. "Peak" is `VmHWM`, sampled from `/proc/<pid>/status` every 0.25 s. llama.cpp b12904, `-ngl 0`, 4 threads, context 2048 unless stated. Prompt: `tasks/rung2/prompts/grid_walk.txt`.

## 1. Memory with and without `--load-mode none`

Source: repo (`memory.json`, `bigmodel.json`). The default load maps the file (`RssFile`) and also shows a private copy (`RssAnon`). With `--load-mode none` the weights are read once into private memory.

| Model | Runner and CPU | Run | File GiB | Peak, default | Peak, none | Saved |
| --- | --- | --- | --- | --- | --- | --- |
| qwen35-4b | x64, Intel Xeon 6975P-C | 46936021433 | 2.81 | 5.77 | 3.61 | 2.16 |
| qwen35-9b | x64, Intel Xeon 6975P-C | 46936021433 | 5.75 | 10.90 | 6.00 | 4.90 |
| ornith-1-5-9b | x64, AMD EPYC 9V74 | 46936021433 | 5.38 | 8.62 | 5.65 | 2.97 |
| qwen35-4b | arm64 | 46936038235 | 2.81 | 5.71 | 3.54 | 2.17 |
| qwen35-9b | arm64 | 46936038235 | 5.75 | 10.79 | 5.89 | 4.90 |

For models up to 9B the saving is 2 to 5 GiB. With `none` the peak is the file size plus 0.1 to 1.4 GiB across all models in section 2 (below the file size where swap was used). Speed is unchanged (qwen35-9b x64: 3.85 tok/s default, 3.92 with none). `cache_ram_0`: no change. `ctx_checkpoints_0`: saves 0.09 GiB. `kv_q8_0`: saves 0.03 GiB (qwen35-4b x64).

Context cost, default load:

| Model | Run | 2048 | 4096 | 8192 | Growth |
| --- | --- | --- | --- | --- | --- |
| qwen35-4b x64 | 46936021433 | 5.77 | 5.84 | 5.96 | 0.19 |
| ornith-1-5-9b x64 | 46936021433 | 8.62 | 8.69 | 8.81 | 0.19 |
| qwen35-4b arm64 | 46936038235 | 5.71 | 5.77 | 5.90 | 0.19 |
| qwen35-9b x64, arm64 | 46936021433, 46936038235 | 10.90, 10.79 | same | same | 0 total; private memory +0.18, +0.19 |

A KV cache of a small model at 2,048 tokens is a few hundred MB, so it cannot explain a 3 to 5 GiB gap. The gap is the double count of the weights.

### Swap: an open question

Runners on AMD hosts and arm64 report 3 GiB of swap (`swap_total_kib` 3,145,724). Runners on Intel Xeon 6975P-C hosts report none. With `none`, `VmSwap` peaked at 2.84 GiB (gpt-oss-20b, 46940974099), 2.89 GiB (Qwen3-Coder 30B, 46949254959), 2.90 GiB (Qwen3-Coder REAP 25B, 46949273582) and 1.24 GiB (LFM2.5 24B, 46949314231).

`VmHWM` excludes swap, so for the large models "peak" may understate what the process needs on hosts with swap. It is not yet known whether the swapped pages were needed at the same moment as the resident peak, or were pushed out while the freshly downloaded file filled the page cache. Until a lab run settles it (record resident plus swap together over time, and repeat with swap turned off), treat the large-model peaks as resident memory only. The one large model measured on a host with no swap, Gemma 4 26B-A4B, ran at 13.22 GiB (Q3_K_M) and 11.83 GiB (IQ3_XXS).

Disk: 145 GB root, 82 to 111 GB free (`raw/probe/df-hT.txt`, runs 46936021433 and 46936038235).

## 2. Every model load-tested

Source: repo. Speed is one sequence in the `load_mode_none` arm. Last column is the `llama-bench` generation line (`-p 512 -n 64 -r 1`) where run. All loaded. `any_oom` was no everywhere.

| Model (file) | File GiB | Params, total / active (B) | Run | Runner, CPU | Peak, none | Peak, default | Speed, none | bench tg |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen35-4b | 2.81 | 4 / 4 | 46936021433 | x64, Intel 6975P-C | 3.61 | 5.77 | 6.55 | n/a |
| qwen35-9b | 5.75 | 9 / 9 | 46936021433 | x64, Intel 6975P-C | 6.00 | 10.90 | 3.92 | n/a |
| ornith-1-5-9b | 5.38 | 9 / 9 | 46936021433 | x64, AMD 9V74 | 5.65 | 8.62 | 6.18 | n/a |
| qwen35-4b | 2.81 | 4 / 4 | 46936038235 | arm64 | 3.54 | 5.71 | 10.07 | n/a |
| qwen35-9b | 5.75 | 9 / 9 | 46936038235 | arm64 | 5.89 | 10.79 | 5.80 | n/a |
| Gemma 4 12B Q4_K_M | 6.63 | 12 / 12 | 46937541082 | x64, Intel 8370C | 7.99 | 12.88 | 2.99 | 3.01 |
| Qwen2.5-Coder 14B Q4_K_M | 8.37 | 14 / 14 | 46937517580 | x64, AMD 9V74 | 8.91 | 14.40 | 3.40 | 3.39 |
| Strand-Rust-Coder 14B Q4_K_M | 8.37 | 14 / 14 | 46949334169 | x64, AMD 7763 | 8.91 | 14.53 | 3.11 | 3.24 |
| LFM2.5 24B-A2B Q3_K_XL | 10.20 | 24 / 2.45 | 46949314231 | x64, AMD 9V45 | 10.34 | 10.40 | 13.56 | 13.90 |
| Qwen3-Coder REAP 25B-A3B Q3_K_XL | 11.33 | 25 / 3 | 46949273582 | x64, AMD 9V45 | 11.18 | 11.66 | 11.80 | 15.33 |
| gpt-oss-20b Q4_K_M | 10.83 | 21 / 3.6 | 46940974099 | x64, AMD 9V74 | 10.97 | 14.71 | 10.62 | 10.93 |
| gpt-oss-20b Q4_K_M | 10.83 | 21 / 3.6 | 46946039442 | arm64 | 11.06 | 14.59 | 12.47 | 14.04 |
| Qwen3.6-35B-A3B UD-IQ2_M | 10.73 | 35 / 3 | 46949233146 | x64, Intel 8573C | 11.14 | 11.14 | 7.40 | 7.50 |
| Qwen3-Coder 30B-A3B UD-IQ3_XXS | 11.97 | 30.5 / 3.3 | 46949254959 | x64, AMD 9V74 | 11.77 | 12.30 | 6.02 | 6.94 |
| Gemma 4 26B-A4B UD-Q3_K_M | 11.85 | 26 / 4 | 46940993968 | x64, Intel 6975P-C | 13.22 | 14.34 | 5.31 | 5.60 |
| Gemma 4 26B-A4B UD-IQ3_XXS | 10.63 | 26 / 4 | 46949294032 | x64, Intel 6975P-C | 11.83 | 14.21 | 5.09 | 5.59 |

- Everything up to a 12.0 GiB file loaded on one free runner.
- Mixture-of-experts models use 2.5 to 4 B parameters per token and write as fast as small models. LFM2.5 24B, REAP 25B and gpt-oss-20b are the fastest large models measured.
- 14B dense models write at about 3 tok/s.
- Speed depends on the CPU drawn. x64 is a lottery (Intel 6975P-C, 8573C, 8370C; AMD 9V74, 9V45, 7763). arm64 is always Neoverse-N2. qwen35-9b ran at 3.92 tok/s on Intel 6975P-C (46936021433) and 6.8 on AMD 9V45 in the server run (46936071764).
- Code quality of the Q2 and Q3 files is not measured here. Only a board can decide that.
- A 14B model split over several runners generated at 2.2 tok/s (`results/split/latest`, run 46786229020) against 3.40 on one runner (46937517580).

## 3. Parallel slots, x64 and arm64

Source: repo (`batched.json`). `llama-batched-bench -npp 512 -ntg 128 -npl N -c 8192`. Generation tok/s.

| Model | Runner | Run | 1 | 2 | 4 | Gain at 4 |
| --- | --- | --- | --- | --- | --- | --- |
| qwen35-4b | x64 | 46936054118 | 10.52 | 12.66 | 15.63 | 1.5x |
| qwen35-4b | arm64 | 46946023586 | 9.26 | 10.54 | 24.84 | 2.7x |
| qwen35-9b | x64 | 46936054118 | 3.75 | 4.58 | 7.00 | 1.9x |
| qwen35-9b | arm64 | 46946023586 | 5.76 | 5.98 | 14.95 | 2.6x |
| gemma4-e4b | x64 | 46946054137 | 6.64 | 9.22 | 16.03 | 2.4x |
| qwen3-8b | x64 | 46946054137 | 4.14 | 5.52 | 9.46 | 2.3x |

Four sequences share one pass over the weights. That is why arm64 with four slots is the default for generation. In a real run the realised rate is lower than the bench, because prompts must be read too: the first arm64 pipeline run realised about 7 generated tok/s for the 9B and about 9 for gpt-oss-20b (run 46953714539, notes).

## 4. Thread counts

Source: repo (`threads.json`). `llama-bench -p 512 -n 128 -r 2`. Generation tok/s.

| Model | Runner, CPU | Run | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- | --- | --- |
| qwen35-4b | x64, Intel 6975P-C | 46936021433 | 3.40 | 6.10 | 5.22 | 6.47 |
| qwen35-9b | x64, Intel 6975P-C | 46936021433 | 1.95 | 3.67 | 3.14 | 3.82 |
| ornith-1-5-9b | x64, AMD 9V74 | 46936021433 | 4.23 | 6.53 | 6.65 | 6.02 |
| qwen35-4b | arm64 | 46936038235 | 3.03 | 5.75 | 8.41 | 10.37 |
| qwen35-9b | arm64 | 46936038235 | 1.65 | 3.19 | 4.65 | 5.86 |

Prompt speed is best at 4 threads in all five rows. Generation is best at 4 in four of five; ornith on x64 is faster at 3. x64 shows 4 vCPU as 2 cores with 2 threads each, so gains past 2 are small. arm64 has four real cores and scales almost with threads. The generator uses 4.

## 5. Repeatability

Source: repo (`determinism.json`). `--temp 0 --seed 1`, 256 tokens, two runs at 4 threads and two at 1 thread.

| Model | Runner, CPU | Run | 4 threads twice | 1 thread twice | 4 against 1 |
| --- | --- | --- | --- | --- | --- |
| qwen35-4b | x64, Intel 6975P-C | 46936021433 | identical | identical | differ at char 711 |
| qwen35-9b | x64, Intel 6975P-C | 46936021433 | identical | identical | identical |
| ornith-1-5-9b | x64, AMD 9V74 | 46936021433 | identical | identical | differ at char 883 |
| qwen35-4b | arm64 | 46936038235 | identical | identical | identical |
| qwen35-9b | arm64 | 46936038235 | identical | identical | differ at char 882 |

Same job, same threads: identical every time. A different thread count can change the text. Exact repeatability needs one chip type and one thread count, which only arm64 gives. The hidden-test seed is published with every board.

## 6. Server and prompt cache

Source: repo (`results/lab/46936071764/qwen35-9b/server.json`, x64 AMD 9V45). Prompts A B C A B C, same system prompt, `-n 128`, `cache_prompt: true`.

| Mode | Wall s | Peak GiB |
| --- | --- | --- |
| Cold `llama-cli` per prompt, six times | 182.21 | 8.41 |
| One `llama-server` (load 3.5 s) | 135.81 (139.3 with load) | 8.64 |

One server saved 25% of wall time.

| Request | Prompt | Prompt tokens evaluated | `cache_n` |
| --- | --- | --- | --- |
| 1 | apply_ledger | 322 | 0 |
| 2 | clip_spans | 323 | 0 |
| 3 | grid_walk | 323 | 0 |
| 4 | apply_ledger | 4 | 318 |
| 5 | clip_spans | 4 | 319 |
| 6 | grid_walk | 4 | 319 |

An identical prompt re-reads 4 tokens. A different prompt with the same system prompt reused nothing, so shared prefixes were not reused on Qwen3.5. Outside research gives a likely reason (these models keep a running state that cannot be rewound); that reason has not been tested here. The generator runs sample 0 first so later samples of the same task can hit the cache.

## 7. Re-grade of stored answers

Source: notes. The v3 evaluator re-graded 210 stored answers for the seven old Rust tasks. The output is not in the repo. Converter: `v3/eval/tools/import_old_results.py`.

| Old mark | New result | Count |
| --- | --- | --- |
| pass | pass | 44 |
| pass | wrong answer | 7 |
| fail | pass | 13 |
| fail | fail | 146 |

The old marks were wrong in both directions. One false pass is a 9B grid answer that disagrees with the reference on 94 of 2,030 random inputs. The false fails were correct code the old rig could not call, or code the compiler's own fix repairs.

## 8. Signature given against type-hint protocols

Source: repo for the first four rows, notes for the rest. Baseline harness runs, suite `rung2`, 3 tasks. `harness-v1`: interface card (type hints) plus one repair. `harness-v2`: also gives the exact signature.

| Protocol | Run | Models | Cells solved | Source |
| --- | --- | --- | --- | --- |
| harness-v1 | 46794173821 | 3 | 6 of 9 | repo |
| harness-v2 | 46795473940 | 3 | 6 of 9 | repo |
| harness-v1 | 46803313663 | 8 | 4 of 24 | repo |
| harness-v2 | 46806921237 | 8 | 9 of 24 | repo |
| harness-v2, three runs | 46806921237, 46934528145, 46934538307 | 8 | 27 of 72, 9 of 24 each time | notes |
| harness-v1, three runs (one partial) | 46803313663, 46934524420, 46934534010 | 8 | 11 of 60 | notes |

With so few tasks this is a hint, not a ranking. Note that these marks come from the old hand-written tests, which section 7 shows were too weak. The A/B of `v3-whole-fn-1` against `v3-body-only-1` on the new suite is on the roadmap.

## 9. The first pipeline runs

Source: notes, except as stated.

| Run | What | Result |
| --- | --- | --- |
| 46949047818 | First end-to-end run: generate, evaluate, board. 2 models, 3 tasks, 2 samples, x64 | Passed. Clean stops, no token-cap hits, later samples re-read 4 to 5 prompt tokens |
| 46953714539 | First arm64 run: gpt-oss-20b and qwen35-9b, 6 tasks, 4 samples | gpt-oss-20b solved 6 of 6 tasks in four tries (19 of 24 samples); qwen35-9b 4 of 6 (10 of 24). Six tasks cannot separate two models |
| 46952919989 | First full board: eight models, 42 tasks, four samples | Running at the time of writing |

Published boards appear under `results/v3/<run id>/` and will be added here.

## 10. Real-work check on the target project (a public Rust workspace)

Source: repo (`v3/realwork/README.md`). No model was run. The machine had 2 vCPU, so a runner should be faster.

| Fact | Value |
| --- | --- |
| Mutants made by cargo-mutants 27.1.0 in three crates | 1,343 |
| Caught / missed / unviable / timeout | 1,084 / 211 / 41 / 7 |
| Survivors that look like fair unit-test tasks (pure code) | 181 |
| Survivors needing files, git, a process or the clock | 27 |
| Survivors in constant initialisers, skipped | 3 |
| Prompt size, median / p90 (208 records, full) | 785 / 2,126 tokens |
| Time to check one proposed test, warm, mean | 2.3 s unsandboxed; 7 to 13 s in the Docker sandbox |
| Hand-written killing tests accepted | 10 of 10 |
| Deliberately bad tests rejected | 4 of 4 |

Model time, not checking time, sets the pace.

## 11a. Why runners were being shut down mid-job (2026-12-02)

Seven generate jobs ended with "The runner has received a shutdown signal" and uploaded nothing. The cause is memory, and it has two parts.

**Part 1: the server's RAM prompt cache.** The pinned `llama-server` build keeps finished prompts in a RAM cache that defaults to 8,192 MiB (`--cache-ram`). We never asked for it and never passed the flag. It grows while the job runs.

**Part 2: the KV cache was far larger than the guard believed.** The memory guard guessed 0.05 GiB per 2,048 tokens per slot. The real size depends on the model's design. For DeepSeek-Coder 6.7B (32 layers, 32 KV heads of 128) it is 8.0 GiB at 4 slots of 4,096 tokens, twice the model file.

**The A/B that shows it.** Same model (DeepSeek-Coder 6.7B), same 240 requests, same arm64 runner type, one line of memory facts every 30 seconds.

| | Cache at the build default (run 46981577491) | Cache off (run 46981591741) |
| --- | --- | --- |
| Server memory at the start | 11.84 GiB | 11.84 GiB |
| Server memory later | climbed to 14.77 GiB | flat at 11.93 GiB |
| Swap used | all 3.0 GiB | none |
| Memory available at the end | 0.12 GiB | 2.79 GiB |
| Outcome | runner shut down at 208 of 240 | finished 240 of 240 |

**What changed.** The generator passes `--cache-ram 0`, prints the memory line every 30 seconds (the job log is streamed, so the lines survive a dead runner), records a telemetry summary in `generation.json`, and the guard reads layers and KV heads from the model header to size the KV cache.

**What this means for earlier numbers.**
- The open swap question in section 2 is answered for this case: the swap use came from the growing cache.
- Jobs that survived before this fix also ran with a growing cache. Any of them that reached swap ran slower than it should have, so speed figures from long runs before 2026-12-02 22:30 UTC are lower bounds.
- One A/B on one model proves the mechanism. The six lost models are being re-run on the fixed code (runs 46986055344 and 46986069041); their heartbeat lines will show whether each one now stays flat.

## 11b. First boards, first sets, and the second memory A/B (2026-12-02)

**Second memory A/B.** Gemma 4 12B, same 240 QUORRA requests. Cache at the build default: server memory climbed to 14.84 GiB, swap filled, runner shut down at 223 of 240. Cache off (`--cache-ram 0`): flat at 10.0 GiB, finished 240 of 240. Two models now show the same mechanism.

**Full board, small models** (run 46952919989, 42 tasks, 4 samples, x64; DeepSeek from its re-run 46986055344 on arm64). Solved at pass@4: Gemma 4 E4B 18, Qwen3.5-9B 16, Gemma 4 E2B 12, Qwen3-8B 11, Ornith 1.5 9B 9, DeepSeek-Coder 6.7B 5. None of the neighbours is separable (McNemar). Granite 4.2 8B is incomplete (40 generation errors on the old code, which ran with the growing cache) and Qwen3.5-4B has one evaluator infra error ("counts exceed cases run" on decode_varint s1, to investigate). Together the small models solve 25 of 42.

**Large-model board** (run 46957403166, arm64): gpt-oss-20b 30 of 42, Qwen3.5-9B 16 of 42, separable (p=0.0013). The five lost large models are being re-run on the fixed code (46986069041; Qwen3.6-35B-A3B has finished).

**Memory fix confirmed on the large models.** The re-runs of Gemma 4 26B-A4B IQ3, Qwen3.6-35B-A3B, Qwen3-Coder-30B-A3B and Qwen3-Coder-REAP-25B-A3B (run 46986069041) all finished 168 of 168 with no swap used: server memory 11.4 to 13.0 GiB at the start and within 0.4 GiB of that at the end. All four had died before the fix. Gemma 4 12B is still generating.

**Large-model board, complete** (run 46986069041, arm64, 42 tasks, 4 samples, memory fix in place). Solved at pass@4: Gemma 4 26B-A4B IQ3 33 of 42 (79%, 64 to 88), Qwen3.6-35B-A3B 26, Qwen3-Coder-30B-A3B 25, Qwen3-Coder-REAP-25B-A3B 23. With gpt-oss-20b's 30 from run 46957403166, the Gemma 26B IQ3 is the strongest model measured so far, though not separable from gpt-oss or Qwen3.6 on 42 tasks. Gemma 4 12B is incomplete: memory stayed flat (8.4 to 9.3 GiB, no swap) but it is a dense 12B and too slow for one arm64 job; 38 requests were cut by the job deadline (about 101 runner-seconds per attempt against 47 to 71 for the MoE models).

**Granite 4.2 8B, re-run on the fixed code** (run 47006430693, x64): complete, 10 of 42 at pass@4.

**Sets after the complete baseline** (version 3). All families: Gemma 4 E4B, gpt-oss-20b, Qwen3.6-35B-A3B, Gemma 4 26B-A4B IQ3. Selection tasks solved 97% (91 to 100), held-out test tasks 8 of 8. The builder stopped because no further configuration adds a solved task. Still one suite and one run per model, so treat it as low confidence. Per-family sets still lack data.

**LFM2.5-24B-A2B** (run 46960001301, its thinking cannot be turned off; old code): 37 passes in 146 graded answers, 22 lost to generation errors near the end of a 4.8-hour job, 25 replies hit the token cap. Not ranked (incomplete). Adding it does not change the first set.

**Evaluator fix.** A runner that stopped before its first case made the judge report one mismatch with zero cases run, which the output check refused as unusable, so the answer was graded "infra" instead of failed (Qwen3.5-4B, decode_varint s1). The check now allows the one extra mismatch the judge reports for the first missing case.

**First sets** (`results/v3/sets/sets-2026-12-03.md`, from 1,807 labelled attempts). For all task families together the set builder picks Gemma 4 E4B, then gpt-oss-20b, and stops: no other configuration's added gain has a bootstrap lower bound above zero. On the 34 selection tasks the pair solves 74% (59 to 88); on the 8 held-out test tasks 75% (38 to 100). Per-family sets: not enough data in any family (each has 1 to 4 tasks; the builder wants 10). Low confidence: one suite, one run per model, and 1,049 attempts dropped as missing or infra (lost and incomplete models).

**First set-run** (46962061007, 8 hard tasks, three rounds): Qwen3.5-4B fresh solved 0, Qwen3.5-9B fresh solved 2, Qwen3.5-9B repair solved 0 of the 6 left. The round machinery works end to end. One run is not evidence about repair in general, but it matches the research note that repair pays mainly from larger models up.

**QUORRA contrarian formaliser** (`results/v3-quorra/46969809089/table.md`, corpus E6, 15 models, 4 samples). Experimental and advisory.
- Recall of the 5 known disputed ids: 4 of 5 for Gemma 4 12B, Gemma 4 26B (both quants), Qwen3-Coder-30B and Ornith; 1 to 3 for the rest.
- Noise (labels only): 0.4 to 2.0 extra questions per requirement; every model stays inside the budget of about 5.
- Stability: most models give the same label on all samples for 93% to 100% of scenarios.
- Cost: 3.8 to 19 runner-minutes per 60 scenarios; LFM2.5 43 minutes and 16 invalid replies (its thinking cannot be turned off).
- New disagreements that many models agree on, for a person to adjudicate: 2.11 (11 models), 3.05 (10), 3.02 (9), 1.05 (8), 1.06 (6). Most go in the more cautious direction ("needs the key" where the trio said "no approval"). Whether any is a real gap the trio missed is a human decision through a QUORRA card; no model decides it.
- **Adjudicated by people (FlynnOS lead and owner, 2 December 2026):** 1.05 and 1.06 are real gaps the Claude trio missed (now D-105 and D-106). 2.11, 3.02, 3.05 and 4.02 were already settled by existing decisions. Recorded in `corpora/E6/adjudicated.json`; the table now has a section against these decisions.
- Gemma 4 26B-A4B (both quants), Qwen3.5-4B and Granite 4.2 8B found both real gaps in every sample. Of those, Gemma 4 26B-A4B (Q3_K_M) also has recall 4 of 5, noise 1.0 per requirement, full stability, and only one new id not yet adjudicated (5.12). Qwen3-Coder-30B, earlier the lowest-noise candidate, found neither gap.
- This meets the target project's adoption bar on corpus E6 for Gemma 4 26B-A4B. One corpus only; E7 follows when its stage-2 requirements exist.

## 11d. Suite 2, the other four models, and a quant surprise (2026-12-03)

Four more models on the 83-task suite (run 47154739110, arm64, 4 samples, generation split across runners; all complete):

| model | pass@4 | pass@1 |
| --- | --- | --- |
| Gemma 4 26B-A4B (Q3_K_M) | 56 of 83 (67%, 57 to 77) | 49 |
| Qwen3-Coder-REAP-25B-A3B | 32 (39%) | 25 |
| Gemma 4 E2B | 20 (24%) | 12 |
| Qwen3-8B | 17 (20%) | 16 |

**Quant surprise.** The higher-quality Gemma 4 26B (Q3_K_M) solved 56; the smaller IQ3 quant of the same model solved 63 on run 47036852701. The better quant scored lower. On 83 tasks the intervals overlap (57 to 77 against 66 to 84), so this may be sampling noise, but it is the first sign that a smaller quant is not strictly worse here. The second run of the top four (in progress) includes the IQ3 again and will show whether 63 holds.

**Sets with all ten suite-2 models** (`results/v3/sets/sets-2026-12-03c.md`): all families now pick gpt-oss-20b + Gemma 4 26B-A4B (the full-quality one), selection 81% (70 to 90), held-out 10 of 16. Per family: text, state and numeric each pick a two-model set. Still one run per model; the second run (in progress) is the stability check.

## 11c. Suite version 2: first board, first per-family sets, mutant run on the current target (2026-12-03)

**Board on 83 tasks** (run 47036852701, arm64, 4 samples, generation split across 14 jobs; every model complete). Solved at pass@4:

| model | pass@4 | pass@1 | hit token cap |
| --- | --- | --- | --- |
| Gemma 4 26B-A4B IQ3 | 63 (76%, 66 to 84) | 46 | 15% |
| gpt-oss-20b | 54 (65%, 54 to 74) | 36 | 3% |
| Qwen3.6-35B-A3B | 43 (52%, 41 to 62) | 33 | 24% |
| Gemma 4 E4B | 40 (48%, 38 to 59) | 31 | 25% |
| Qwen3-Coder-30B-A3B | 37 (45%, 34 to 55) | 30 | 6% |
| Qwen3.5-9B | 27 (33%, 23 to 43) | 16 | 14% |

- Gemma 4 26B IQ3 leads again but is not separable from gpt-oss-20b (p=0.064). gpt-oss-20b is separable from Qwen3.6 (p=0.027).
- Together the six solve 70 of 83. No model solves 13 tasks: add_fractions, batched_bench_row, gnu_time_block, hex_dump_line, interp_table, kv_line, llama_timing_line, metrics_record, parse_cidr, parse_cron_field, parse_query, rustc_diag_header, time_add. Five of the six new log-format tasks are among them.
- The token cap is a real limit for three models (15 to 25% of answers truncated). A larger cap for those models is a cheap experiment.

**Per-family sets** (`results/v3/sets/sets-2026-12-03b.md`, suite 2 only). Each family now has enough tasks for the builder:
- all families: gpt-oss-20b + Gemma 4 E4B; selection 76% (66 to 87), held-out 8 of 16;
- numeric: Qwen3.6-35B-A3B alone; selection 65%, held-out 2 of 5;
- state: Gemma 4 E4B + gpt-oss-20b; selection 96%, held-out 2 of 2;
- text: gpt-oss-20b + Gemma 4 26B IQ3; selection 61%, held-out 7 of 9.
Low confidence: one run per model, six models, small held-out splits. The point is that the per-family machinery now has data to work with.

**Mutant killers at target commit 68fa22f** (run 47047548090, the refreshed 16 mutants). Not a usable result: all 14 privacy-gate mutants were graded "infra" because that package's CLI integration tests fail inside the run sandbox on the unmodified code, so the baseline check refused the package. The 2 flynn mutants were graded: one test from Qwen3.5-9B accepted. A fix (exclude targets that fail on the unmodified code, record them, never count them) is being built; the run is repeated after it.

## 11e. The second run of the top four measures the hidden seed, not the model (2026-12-03)

Run 47183100659 was dispatched on the first account as the stability check for the
top four models on suite 2, and finished after the move; its board was imported
here unchanged.

**Every one of its 1,328 replies is byte-identical to run 47036852701's**, all four
models, all four samples per task. Generation on arm64 reproduces exactly, which is
what section 5 says it should do: one chip type, one thread count, fixed seeds. So
repeating a configuration on one architecture is not a second sample of anything in
the model, and the backlog item "a second run per model for stability" cannot
measure sampler variance that way. To measure that, a run has to vary the sampler
seeds.

What did change between the two runs is the hidden seed (4764000334515816628, then
3369872201081485443) and the evaluator hash. So the pair measures something else,
and something more useful: how much an accepted answer depends on which hidden cases
it was asked.

| Model | run 47036852701 | run 47183100659 | lost | gained | exact McNemar |
| --- | --- | --- | --- | --- | --- |
| gemma4-26b-a4b-iq3 | 63/83 (66-84) | 63/83 (66-84) | 0 | 0 | 1.0 |
| gpt-oss-20b | 54/83 (54-74) | 54/83 (54-74) | 6 | 6 | 1.0 |
| qwen36-35b-a3b | 43/83 (41-62) | 44/83 (42-63) | 6 | 7 | 1.0 |
| gemma4-e4b | 40/83 (38-59) | 34/83 (31-52) | 7 | 1 | 0.0703 |

The counts barely move; which tasks pass does. Between 0 and 18 percent of each
model's accepted answers pass one seed and fail another, and the best model is the
only one at zero. Newly failing for gemma4-e4b: apply_inventory, apply_ledger,
clip_spans, dependency_order, lru_trace, split_fields, strip_comments. For
gpt-oss-20b: decode_base32, eval_rpn, rle_decode, spiral_order, strip_comments,
to_base. Fourteen tasks went unsolved by all four.

Two things follow. A single run's per-task verdict is noisier than its headline
count looks, which matters because the set builder works from per-task estimates.
And this is a measurement of the checker's discriminating power at this case count,
not of the models: an answer that passes one seed and fails the next was only
accidentally correct.

## 11f. Concurrent jobs: 20 on the first account, 7 to 9 on the second (2026-12-03)

Full record in [notes/concurrency-2026-12-03.md](notes/concurrency-2026-12-03.md).
Method: `scripts/peak_concurrency.py` over published job timings, and
`.github/workflows/concurrency-probe.yml` for a live measurement.

GitHub documents 20 concurrent standard-runner jobs for a Free account. That had
been assumed here, never measured, and it is wrong for the new account.

| Probe | Asked for | Peak concurrent | Run |
| --- | --- | --- | --- |
| x64, one repository, empty queue | 24 | 7 | 47222084761 |
| arm64, one repository, empty queue | 24 | 8 | 47223594734 |
| arm64, one repository, empty queue | 24 | 9 | 47224813007 |
| arm64, two repositories at once | 48 | **9 combined** | 47224813007 with a second repository |
| the first suite-2 round here | 39 | 6 | 47210061585 (cancelled) |
| first account, account-wide survey, 14 days | — | **20** | peak at 2026-11-29T05:40:32Z |

So the documented figure is reachable: the first account hits exactly 20. This
account, one day old, does not. It is not per-architecture (arm64 beat x64), not a
queueing artefact (empty queue, one architecture), not per-repository (two
repositories share one pool, which is what GitHub documents), and the first
account's earlier ceiling of 10 was a cap the owner had agreed with another team,
not GitHub's. Undocumented new-account throttling is what is left.

Also measured, from the same survey: of the 57 non-archived repositories the first
account owns, three use Actions, and `gguf-runner-smoke` is 60 percent of its
Actions time (181 of about 300 job-hours in 14 days) from a tenth of its jobs.
`v3 run` alone is 45 percent of the account's time across 106 jobs.

## 11. Not verifiable from the repo alone

| Fact | Source |
| --- | --- |
| The 210-answer re-grade (section 7) | notes |
| The repeat harness runs (section 8) | notes; the runs exist in the Actions tab |
| The first pipeline runs and results (section 9) | notes; the runs exist in the Actions tab |
| Hostile answers contained on a real runner | the `v3 selftest` workflow runs in the Actions tab |
| All tasks passed admission in CI | the `v3 admit` workflow runs in the Actions tab |
| A second reader solved all 42 tasks from the prose | notes; the repo holds the one prose fix it produced |
| Why Qwen3.5 does not reuse shared prefixes | outside research |
| Research claims used in the roadmap | outside research, not re-run here |
