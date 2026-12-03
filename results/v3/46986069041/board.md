# v3 board, run 46986069041

- sha: `024b4ad4387f57c8888ed9be78e080520fb036ed`
- suite hash: `d600806e668dcfe3ab1c1698d7b5b2befdede83447f566bf79b6a9ca8cd5fef3` (matches catalog.json)
- evaluator hash: `0cba07402be4d9135c1d61db721bb2196145b9b3c92ade7623ded96889c111d4`
- hidden seed: `8903596853826797625`
- llama.cpp: b12904-b7a59f3f5
- 42 tasks x 4 samples. Sample s0 is temperature 0; the rest are temperature 0.7.

Rates show the share, the count, and the Wilson 95% interval in brackets.

## Ranking

pass@4, then pass@1, then mean pass rate; neighbours compared with exact McNemar on per-task pass@4, alpha 0.05.

| # | model | configuration | pass@4 | pass@1 (temp 0) | mean pass rate | vs next |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | gemma4-26b-a4b-iq3 | gemma4-26b-a4b-iq3 / v3-whole-fn-1 / prefill / t1 p0.95 k64 m0 | 79% (33/42, 64-88) | 52% (22/42, 38-67) | 60% (100/168, 52-67) | not separable from qwen36-35b-a3b (p=0.118) |
| 2 | qwen36-35b-a3b | qwen36-35b-a3b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0 | 62% (26/42, 47-75) | 36% (15/42, 23-51) | 40% (68/168, 33-48) | not separable from qwen3-coder-30b-a3b (p=1) |
| 3 | qwen3-coder-30b-a3b | qwen3-coder-30b-a3b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0 | 60% (25/42, 44-73) | 43% (18/42, 29-58) | 46% (77/168, 38-53) | not separable from qwen3-coder-reap-25b-a3b (p=0.727) |
| 4 | qwen3-coder-reap-25b-a3b | qwen3-coder-reap-25b-a3b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0 | 55% (23/42, 40-69) | 36% (15/42, 23-51) | 42% (71/168, 35-50) |  |

## pass@k

| model | pass@1 | pass@2 | pass@3 | pass@4 |
| --- | --- | --- | --- | --- |
| gemma4-26b-a4b-iq3 | 52% (22/42, 38-67) | 69% (29/42, 54-81) | 74% (31/42, 59-85) | 79% (33/42, 64-88) |
| qwen36-35b-a3b | 36% (15/42, 23-51) | 48% (20/42, 33-62) | 55% (23/42, 40-69) | 62% (26/42, 47-75) |
| qwen3-coder-30b-a3b | 43% (18/42, 29-58) | 55% (23/42, 40-69) | 60% (25/42, 44-73) | 60% (25/42, 44-73) |
| qwen3-coder-reap-25b-a3b | 36% (15/42, 23-51) | 45% (19/42, 31-60) | 55% (23/42, 40-69) | 55% (23/42, 40-69) |

## Cost and stops

| model | solved tasks | solved per generation hour | generated tokens per solved task | generated tokens per second | hit token cap | statuses |
| --- | --- | --- | --- | --- | --- | --- |
| gemma4-26b-a4b-iq3 | 33 | 9.973 | 2254.0 | 6.24 | 5% (8/168, 2-9) | compile_error 13, pass 100, truncated 8, wrong_answer 47 |
| qwen36-35b-a3b | 26 | 11.915 | 3587.2 | 11.87 | 14% (23/168, 9-20) | compile_error 12, pass 68, truncated 23, wrong_answer 65 |
| qwen3-coder-30b-a3b | 25 | 8.147 | 2627.0 | 5.95 | 1% (1/168, 0-3) | compile_error 16, pass 77, truncated 1, wrong_answer 74 |
| qwen3-coder-reap-25b-a3b | 23 | 8.424 | 2672.0 | 6.25 | 0% (0/168, 0-2) | compile_error 16, pass 71, wrong_answer 81 |

## Columns

Each column below is one configuration (model, protocol, request path, sampler for samples 1 and up):

1. gemma4-26b-a4b-iq3: gemma4-26b-a4b-iq3 / v3-whole-fn-1 / prefill / t1 p0.95 k64 m0
2. qwen36-35b-a3b: qwen36-35b-a3b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0
3. qwen3-coder-30b-a3b: qwen3-coder-30b-a3b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0
4. qwen3-coder-reap-25b-a3b: qwen3-coder-reap-25b-a3b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0

## Model x task (samples passed / samples run)

| task | gemma4-26b-a4b-iq3 | qwen36-35b-a3b | qwen3-coder-30b-a3b | qwen3-coder-reap-25b-a3b |
| --- | --- | --- | --- | --- |
| accept_if_current | 4/4 | 4/4 | 4/4 | 4/4 |
| add_fractions | 0/4 | 0/4 | 0/4 | 0/4 |
| apply_inventory | 4/4 | 1/4 | 0/4 | 0/4 |
| apply_ledger | 4/4 | 0/4 | 2/4 | 4/4 |
| bit_runs | 2/4 | 0/4 | 4/4 | 4/4 |
| book_slots | 4/4 | 4/4 | 3/4 | 4/4 |
| checked_range_sum | 0/4 | 1/4 | 0/4 | 0/4 |
| clip_spans | 4/4 | 4/4 | 4/4 | 4/4 |
| column_align | 2/4 | 1/4 | 2/4 | 2/4 |
| compare_versions | 2/4 | 0/4 | 0/4 | 0/4 |
| decode_varint | 3/4 | 0/4 | 2/4 | 2/4 |
| eval_rpn | 0/4 | 0/4 | 0/4 | 0/4 |
| fnv1a64_hex | 4/4 | 4/4 | 4/4 | 4/4 |
| glob_match | 2/4 | 1/4 | 0/4 | 0/4 |
| grid_walk | 0/4 | 1/4 | 4/4 | 3/4 |
| hex_dump_line | 0/4 | 0/4 | 0/4 | 0/4 |
| interval_difference | 1/4 | 2/4 | 0/4 | 1/4 |
| kv_line | 0/4 | 2/4 | 0/4 | 0/4 |
| lru_trace | 0/4 | 1/4 | 1/4 | 0/4 |
| luhn_mixed | 2/4 | 0/4 | 0/4 | 1/4 |
| merge_events | 4/4 | 4/4 | 4/4 | 4/4 |
| pack_fields | 4/4 | 4/4 | 1/4 | 4/4 |
| parse_duration | 0/4 | 0/4 | 2/4 | 0/4 |
| parse_ipv4 | 3/4 | 2/4 | 4/4 | 1/4 |
| parse_roman | 2/4 | 0/4 | 0/4 | 0/4 |
| quote_brackets | 4/4 | 4/4 | 4/4 | 3/4 |
| retry_delay_ms | 4/4 | 2/4 | 4/4 | 4/4 |
| ring_ops | 4/4 | 0/4 | 0/4 | 0/4 |
| rle_decode | 2/4 | 2/4 | 0/4 | 3/4 |
| scale_round | 1/4 | 3/4 | 3/4 | 1/4 |
| spiral_order | 4/4 | 2/4 | 4/4 | 0/4 |
| split_fields | 1/4 | 0/4 | 0/4 | 0/4 |
| stack_machine | 4/4 | 4/4 | 4/4 | 4/4 |
| sum_money | 1/4 | 0/4 | 0/4 | 0/4 |
| time_add | 0/4 | 0/4 | 0/4 | 0/4 |
| to_base | 4/4 | 0/4 | 1/4 | 2/4 |
| tokenize | 1/4 | 0/4 | 3/4 | 0/4 |
| top_k_stable | 4/4 | 2/4 | 4/4 | 4/4 |
| undo_redo | 4/4 | 4/4 | 4/4 | 4/4 |
| unescape | 4/4 | 4/4 | 2/4 | 0/4 |
| window_dedupe | 4/4 | 3/4 | 3/4 | 4/4 |
| wrap_words | 3/4 | 2/4 | 0/4 | 0/4 |

## What each model adds (tasks solved at pass@4 by the row model and not by the column model)

| row adds over column | gemma4-26b-a4b-iq3 | qwen36-35b-a3b | qwen3-coder-30b-a3b | qwen3-coder-reap-25b-a3b |
| --- | --- | --- | --- | --- |
| gemma4-26b-a4b-iq3 | - | 11 | 11 | 11 |
| qwen36-35b-a3b | 4 | - | 7 | 8 |
| qwen3-coder-30b-a3b | 3 | 6 | - | 5 |
| qwen3-coder-reap-25b-a3b | 1 | 5 | 3 | - |

Greedy order (each step takes the model that solves the most tasks not yet solved):

1. gemma4-26b-a4b-iq3: +33 (accept_if_current, apply_inventory, apply_ledger, bit_runs, book_slots, clip_spans, column_align, compare_versions, decode_varint, fnv1a64_hex, glob_match, interval_difference, luhn_mixed, merge_events, pack_fields, parse_ipv4, parse_roman, quote_brackets, retry_delay_ms, ring_ops, rle_decode, scale_round, spiral_order, split_fields, stack_machine, sum_money, to_base, tokenize, top_k_stable, undo_redo, unescape, window_dedupe, wrap_words); 33 covered
2. qwen36-35b-a3b: +4 (checked_range_sum, grid_walk, kv_line, lru_trace); 37 covered
3. qwen3-coder-30b-a3b: +1 (parse_duration); 38 covered
4. qwen3-coder-reap-25b-a3b: +0 (nothing new); 38 covered

## Incomplete models (not ranked)

- **gemma4-12b** (compile_error 16, infra 39, pass 63, truncated 16, wrong_answer 34)
  - infra gemma4-12b/bit_runs/s0: evaluator error: InfraError: judge output unusable in public mode: counts exceed cases run
  - infra gemma4-12b/stack_machine/s1: generation failed (stop_reason error)
  - infra gemma4-12b/stack_machine/s2: generation failed (stop_reason error)
  - infra gemma4-12b/stack_machine/s3: generation failed (stop_reason error)
  - infra gemma4-12b/sum_money/s1: generation failed (stop_reason error)
  - infra gemma4-12b/sum_money/s2: generation failed (stop_reason error)
  - infra gemma4-12b/sum_money/s3: generation failed (stop_reason error)
  - infra gemma4-12b/time_add/s0: generation failed (stop_reason error)

## Models

| model | gguf sha256 | architecture | CPU | generation hours |
| --- | --- | --- | --- | --- |
| qwen36-35b-a3b | `2be7ef1ed7e1af8b10d3829102cf9a6c2bd5ddb64d675b4ece23a60799403d43` | aarch64 | n/a | 2.1821 |
| qwen3-coder-30b-a3b | `d6b85d2b6633c55be3751848acc74fab40d28d93b27dabacd96ceabe10962057` | aarch64 | n/a | 3.0685 |
| gemma4-26b-a4b-iq3 | `3b7aec683e176e1d957d007e0fb590611d82aec4db358d99b7f9714b6bc7bfc2` | aarch64 | n/a | 3.3089 |
| qwen3-coder-reap-25b-a3b | `2fd2517e69893c1118b5a4b980b72b7a4de7470d9a956f0401134f724f50fe15` | aarch64 | n/a | 2.7301 |
| gemma4-12b | `0a270ec9fe6b34f4a0d33992b6135117b484ebc4766ab76b51d4ae8c457e4c42` | aarch64 | n/a | 4.725 |
