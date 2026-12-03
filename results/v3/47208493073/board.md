# v3 board, run 47208493073

- sha: `4b9a32a91263d1dc51632fc826ebcda7a80e2317`
- suite hash: `8d97b88bce89cf9b022b16d1165febaec4dd02a9b6418a255b46f1352e528c17` (matches catalog.json)
- evaluator hash: `a881d15d405cfd89089de2fe0208869c7b9e2ec44b3361d70ecca8f3dc980b09`
- hidden seed: `6142903774867702869`
- llama.cpp: b12904-b7a59f3f5
- 3 tasks x 2 samples. Sample s0 is temperature 0; the rest are temperature 0.7.

Rates show the share, the count, and the Wilson 95% interval in brackets.

## Ranking

pass@2, then pass@1, then mean pass rate; neighbours compared with exact McNemar on per-task pass@2, alpha 0.05.

| # | model | configuration | pass@2 | pass@1 (temp 0) | mean pass rate | vs next |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | gemma4-e2b | gemma4-e2b / v3-whole-fn-1 / prefill / t1 p0.95 k64 m0 | 0% (0/3, 0-56) | 0% (0/3, 0-56) | 0% (0/6, 0-39) | not separable from qwen35-4b (p=1) |
| 2 | qwen35-4b | qwen35-4b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0 | 0% (0/3, 0-56) | 0% (0/3, 0-56) | 0% (0/6, 0-39) |  |

## pass@k

| model | pass@1 | pass@2 |
| --- | --- | --- |
| gemma4-e2b | 0% (0/3, 0-56) | 0% (0/3, 0-56) |
| qwen35-4b | 0% (0/3, 0-56) | 0% (0/3, 0-56) |

## Cost and stops

| model | solved tasks | solved per generation hour | generated tokens per solved task | generated tokens per second | hit token cap | statuses |
| --- | --- | --- | --- | --- | --- | --- |
| gemma4-e2b | 0 | 0.0 | n/a | 16.8 | 17% (1/6, 3-56) | truncated 1, wrong_answer 5 |
| qwen35-4b | 0 | 0.0 | n/a | 9.31 | 0% (0/6, 0-39) | compile_error 3, wrong_answer 3 |

## Columns

Each column below is one configuration (model, protocol, request path, sampler for samples 1 and up):

1. gemma4-e2b: gemma4-e2b / v3-whole-fn-1 / prefill / t1 p0.95 k64 m0
2. qwen35-4b: qwen35-4b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0

## Model x task (samples passed / samples run)

| task | gemma4-e2b | qwen35-4b |
| --- | --- | --- |
| grid_walk | 0/2 | 0/2 |
| ring_ops | 0/2 | 0/2 |
| sum_money | 0/2 | 0/2 |

## What each model adds (tasks solved at pass@2 by the row model and not by the column model)

| row adds over column | gemma4-e2b | qwen35-4b |
| --- | --- | --- |
| gemma4-e2b | - | 0 |
| qwen35-4b | 0 | - |

Greedy order (each step takes the model that solves the most tasks not yet solved):

1. gemma4-e2b: +0 (nothing new); 0 covered
2. qwen35-4b: +0 (nothing new); 0 covered

## Incomplete models (not ranked)

None.

## Models

| model | gguf sha256 | architecture | CPU | generation hours |
| --- | --- | --- | --- | --- |
| qwen35-4b | `13c16f426047e2de38cd075bdade4a7bcbc8c774384876f677740cda65f8a983` | aarch64 | n/a | 0.0969 |
| gemma4-e2b | `740185b21d22ceb83a11c3aa62ad5842ef32c70f6096d756bbee85a1e4ec34b8` | aarch64 | n/a | 0.0648 |
