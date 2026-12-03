# v3 board, run 47036852701

- sha: `ff5ca5c08a92ebaf3fd359b72a0127150a2324a2`
- suite hash: `8d97b88bce89cf9b022b16d1165febaec4dd02a9b6418a255b46f1352e528c17` (matches catalog.json)
- evaluator hash: `f76494ac394ef81df9f00d9099eb6bfc0ded348265f51bb006e19697ad86af76`
- hidden seed: `4764000334515816628`
- llama.cpp: b12904-b7a59f3f5
- 83 tasks x 4 samples. Sample s0 is temperature 0; the rest are temperature 0.7.

Rates show the share, the count, and the Wilson 95% interval in brackets.

## Ranking

pass@4, then pass@1, then mean pass rate; neighbours compared with exact McNemar on per-task pass@4, alpha 0.05.

| # | model | configuration | pass@4 | pass@1 (temp 0) | mean pass rate | vs next |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | gemma4-26b-a4b-iq3 | gemma4-26b-a4b-iq3 / v3-whole-fn-1 / prefill / t1 p0.95 k64 m0 | 76% (63/83, 66-84) | 55% (46/83, 45-66) | 57% (188/332, 51-62) | not separable from gpt-oss-20b (p=0.0636) |
| 2 | gpt-oss-20b | gpt-oss-20b / v3-whole-fn-1 / chat / t1 p1 k0 m0 | 65% (54/83, 54-74) | 43% (36/83, 33-54) | 43% (142/332, 38-48) | separable from qwen36-35b-a3b (p=0.0266) |
| 3 | qwen36-35b-a3b | qwen36-35b-a3b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0 | 52% (43/83, 41-62) | 40% (33/83, 30-51) | 34% (114/332, 29-40) | not separable from gemma4-e4b (p=0.648) |
| 4 | gemma4-e4b | gemma4-e4b / v3-whole-fn-1 / prefill / t1 p0.95 k64 m0 | 48% (40/83, 38-59) | 37% (31/83, 28-48) | 33% (111/332, 29-39) | not separable from qwen3-coder-30b-a3b (p=0.678) |
| 5 | qwen3-coder-30b-a3b | qwen3-coder-30b-a3b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0 | 45% (37/83, 34-55) | 36% (30/83, 27-47) | 34% (112/332, 29-39) | not separable from qwen35-9b (p=0.0525) |
| 6 | qwen35-9b | qwen35-9b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0 | 33% (27/83, 23-43) | 19% (16/83, 12-29) | 19% (62/332, 15-23) |  |

## pass@k

| model | pass@1 | pass@2 | pass@3 | pass@4 |
| --- | --- | --- | --- | --- |
| gemma4-26b-a4b-iq3 | 55% (46/83, 45-66) | 64% (53/83, 53-73) | 75% (62/83, 64-83) | 76% (63/83, 66-84) |
| gpt-oss-20b | 43% (36/83, 33-54) | 54% (45/83, 44-65) | 63% (52/83, 52-72) | 65% (54/83, 54-74) |
| qwen36-35b-a3b | 40% (33/83, 30-51) | 46% (38/83, 35-56) | 49% (41/83, 39-60) | 52% (43/83, 41-62) |
| gemma4-e4b | 37% (31/83, 28-48) | 42% (35/83, 32-53) | 46% (38/83, 35-56) | 48% (40/83, 38-59) |
| qwen3-coder-30b-a3b | 36% (30/83, 27-47) | 41% (34/83, 31-52) | 43% (36/83, 33-54) | 45% (37/83, 34-55) |
| qwen35-9b | 19% (16/83, 12-29) | 24% (20/83, 16-34) | 29% (24/83, 20-39) | 33% (27/83, 23-43) |

## Cost and stops

| model | solved tasks | solved per generation hour | generated tokens per solved task | generated tokens per second | hit token cap | statuses |
| --- | --- | --- | --- | --- | --- | --- |
| gemma4-26b-a4b-iq3 | 63 | 7.615 | 2859.0 | 6.05 | 15% (50/332, 12-19) | compile_error 28, pass 188, truncated 50, wrong_answer 66 |
| gpt-oss-20b | 54 | 10.285 | 3603.3 | 10.29 | 3% (10/332, 2-5) | compile_error 55, extraction_failed 1, pass 142, signature_mismatch 1, truncated 10, wrong_answer 123 |
| qwen36-35b-a3b | 43 | 8.75 | 4889.7 | 11.89 | 24% (80/332, 20-29) | compile_error 28, pass 114, signature_mismatch 1, truncated 80, wrong_answer 109 |
| gemma4-e4b | 40 | 9.09 | 5354.4 | 13.52 | 25% (84/332, 21-30) | compile_error 38, pass 111, truncated 84, wrong_answer 99 |
| qwen3-coder-30b-a3b | 37 | 5.196 | 3914.5 | 5.65 | 6% (20/332, 4-9) | compile_error 33, pass 112, truncated 20, wrong_answer 167 |
| qwen35-9b | 27 | 5.347 | 6139.7 | 9.12 | 14% (45/332, 10-18) | banned_construct 1, compile_error 91, pass 62, truncated 45, wrong_answer 133 |

## Columns

Each column below is one configuration (model, protocol, request path, sampler for samples 1 and up):

1. gemma4-26b-a4b-iq3: gemma4-26b-a4b-iq3 / v3-whole-fn-1 / prefill / t1 p0.95 k64 m0
2. gpt-oss-20b: gpt-oss-20b / v3-whole-fn-1 / chat / t1 p1 k0 m0
3. qwen36-35b-a3b: qwen36-35b-a3b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0
4. gemma4-e4b: gemma4-e4b / v3-whole-fn-1 / prefill / t1 p0.95 k64 m0
5. qwen3-coder-30b-a3b: qwen3-coder-30b-a3b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0
6. qwen35-9b: qwen35-9b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0

## Model x task (samples passed / samples run)

| task | gemma4-26b-a4b-iq3 | gpt-oss-20b | qwen36-35b-a3b | gemma4-e4b | qwen3-coder-30b-a3b | qwen35-9b |
| --- | --- | --- | --- | --- | --- | --- |
| accept_if_current | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| add_fractions | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| apply_inventory | 4/4 | 4/4 | 0/4 | 2/4 | 0/4 | 4/4 |
| apply_ledger | 4/4 | 1/4 | 0/4 | 2/4 | 2/4 | 2/4 |
| bank_transfers | 4/4 | 4/4 | 2/4 | 4/4 | 4/4 | 4/4 |
| batched_bench_row | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| bit_runs | 2/4 | 0/4 | 0/4 | 2/4 | 4/4 | 4/4 |
| book_slots | 4/4 | 3/4 | 4/4 | 3/4 | 4/4 | 2/4 |
| bracket_depths | 4/4 | 4/4 | 2/4 | 4/4 | 4/4 | 0/4 |
| checked_range_sum | 0/4 | 0/4 | 1/4 | 0/4 | 0/4 | 0/4 |
| clip_spans | 4/4 | 2/4 | 4/4 | 2/4 | 4/4 | 0/4 |
| column_align | 2/4 | 4/4 | 1/4 | 4/4 | 2/4 | 0/4 |
| compare_natural | 0/4 | 1/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| compare_versions | 2/4 | 1/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| crc8_bits | 4/4 | 4/4 | 4/4 | 4/4 | 0/4 | 0/4 |
| days_between | 3/4 | 4/4 | 2/4 | 3/4 | 4/4 | 0/4 |
| debounce_events | 3/4 | 4/4 | 3/4 | 4/4 | 4/4 | 0/4 |
| decode_base32 | 2/4 | 1/4 | 1/4 | 0/4 | 0/4 | 0/4 |
| decode_varint | 2/4 | 1/4 | 0/4 | 0/4 | 1/4 | 0/4 |
| dependency_order | 2/4 | 4/4 | 1/4 | 1/4 | 1/4 | 0/4 |
| diff_runs | 4/4 | 3/4 | 2/4 | 4/4 | 0/4 | 4/4 |
| digit_sum_base | 4/4 | 4/4 | 4/4 | 4/4 | 1/4 | 4/4 |
| elevator_plan | 1/4 | 0/4 | 2/4 | 2/4 | 0/4 | 0/4 |
| eval_rpn | 0/4 | 1/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| expand_ranges | 1/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| find_balanced | 4/4 | 2/4 | 3/4 | 2/4 | 3/4 | 0/4 |
| fixed_mul | 3/4 | 3/4 | 0/4 | 0/4 | 1/4 | 0/4 |
| floor_mean_stats | 4/4 | 2/4 | 3/4 | 3/4 | 4/4 | 1/4 |
| fnv1a64_hex | 4/4 | 3/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| glob_match | 3/4 | 2/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| gnu_time_block | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| gray_code | 4/4 | 2/4 | 1/4 | 0/4 | 0/4 | 0/4 |
| grid_walk | 0/4 | 3/4 | 4/4 | 0/4 | 2/4 | 1/4 |
| hex_dump_line | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| interp_table | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| interval_difference | 2/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| join_path | 1/4 | 0/4 | 0/4 | 0/4 | 1/4 | 1/4 |
| kv_line | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| llama_timing_line | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| lru_trace | 0/4 | 2/4 | 0/4 | 1/4 | 0/4 | 0/4 |
| luhn_mixed | 3/4 | 0/4 | 1/4 | 1/4 | 0/4 | 0/4 |
| mask_secret | 1/4 | 3/4 | 3/4 | 1/4 | 0/4 | 0/4 |
| merge_events | 4/4 | 1/4 | 4/4 | 3/4 | 4/4 | 0/4 |
| metrics_record | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| mod_pow_checked | 4/4 | 0/4 | 3/4 | 4/4 | 0/4 | 0/4 |
| pack_fields | 4/4 | 2/4 | 4/4 | 3/4 | 1/4 | 0/4 |
| pack_rgb565 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| parse_cidr | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| parse_cron_field | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| parse_duration | 0/4 | 0/4 | 1/4 | 0/4 | 0/4 | 0/4 |
| parse_query | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| parse_roman | 1/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| parse_semver | 3/4 | 2/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| parse_size | 2/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| popcount_ranges | 4/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| proc_mem_line | 1/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| quote_brackets | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 1/4 |
| rate_limiter | 4/4 | 3/4 | 1/4 | 1/4 | 0/4 | 3/4 |
| retry_delay_ms | 4/4 | 4/4 | 3/4 | 3/4 | 4/4 | 2/4 |
| ring_ops | 4/4 | 3/4 | 0/4 | 4/4 | 0/4 | 0/4 |
| rle_decode | 0/4 | 2/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| rotate_outer_ring | 1/4 | 1/4 | 1/4 | 0/4 | 1/4 | 0/4 |
| round_to_multiple | 3/4 | 2/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| rustc_diag_header | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| scale_round | 3/4 | 4/4 | 3/4 | 0/4 | 4/4 | 1/4 |
| seat_groups | 4/4 | 3/4 | 1/4 | 1/4 | 0/4 | 1/4 |
| sliding_max | 1/4 | 4/4 | 3/4 | 4/4 | 3/4 | 1/4 |
| spiral_order | 4/4 | 2/4 | 2/4 | 0/4 | 4/4 | 0/4 |
| split_fields | 1/4 | 0/4 | 0/4 | 1/4 | 0/4 | 0/4 |
| stack_machine | 4/4 | 3/4 | 4/4 | 3/4 | 4/4 | 3/4 |
| strip_comments | 1/4 | 2/4 | 0/4 | 1/4 | 4/4 | 0/4 |
| sum_money | 1/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| text_cursor | 4/4 | 1/4 | 3/4 | 3/4 | 0/4 | 1/4 |
| time_add | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| title_case | 1/4 | 2/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| to_base | 4/4 | 2/4 | 1/4 | 0/4 | 2/4 | 0/4 |
| tokenize | 1/4 | 0/4 | 0/4 | 0/4 | 2/4 | 0/4 |
| top_k_stable | 4/4 | 2/4 | 2/4 | 3/4 | 4/4 | 1/4 |
| undo_redo | 4/4 | 4/4 | 4/4 | 3/4 | 4/4 | 2/4 |
| unescape | 4/4 | 2/4 | 2/4 | 0/4 | 2/4 | 1/4 |
| vending_change | 3/4 | 3/4 | 0/4 | 1/4 | 3/4 | 1/4 |
| window_dedupe | 4/4 | 3/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| wrap_words | 4/4 | 1/4 | 4/4 | 0/4 | 0/4 | 1/4 |

## What each model adds (tasks solved at pass@4 by the row model and not by the column model)

| row adds over column | gemma4-26b-a4b-iq3 | gpt-oss-20b | qwen36-35b-a3b | gemma4-e4b | qwen3-coder-30b-a3b | qwen35-9b |
| --- | --- | --- | --- | --- | --- | --- |
| gemma4-26b-a4b-iq3 | - | 14 | 23 | 24 | 27 | 37 |
| gpt-oss-20b | 5 | - | 16 | 19 | 20 | 29 |
| qwen36-35b-a3b | 3 | 5 | - | 11 | 14 | 21 |
| gemma4-e4b | 1 | 5 | 8 | - | 13 | 18 |
| qwen3-coder-30b-a3b | 1 | 3 | 8 | 10 | - | 16 |
| qwen35-9b | 1 | 2 | 5 | 5 | 6 | - |

Greedy order (each step takes the model that solves the most tasks not yet solved):

1. gemma4-26b-a4b-iq3: +63 (accept_if_current, apply_inventory, apply_ledger, bank_transfers, bit_runs, book_slots, bracket_depths, clip_spans, column_align, compare_versions, crc8_bits, days_between, debounce_events, decode_base32, decode_varint, dependency_order, diff_runs, digit_sum_base, elevator_plan, expand_ranges, find_balanced, fixed_mul, floor_mean_stats, fnv1a64_hex, glob_match, gray_code, interval_difference, join_path, luhn_mixed, mask_secret, merge_events, mod_pow_checked, pack_fields, pack_rgb565, parse_roman, parse_semver, parse_size, popcount_ranges, proc_mem_line, quote_brackets, rate_limiter, retry_delay_ms, ring_ops, rotate_outer_ring, round_to_multiple, scale_round, seat_groups, sliding_max, spiral_order, split_fields, stack_machine, strip_comments, sum_money, text_cursor, title_case, to_base, tokenize, top_k_stable, undo_redo, unescape, vending_change, window_dedupe, wrap_words); 63 covered
2. gpt-oss-20b: +5 (compare_natural, eval_rpn, grid_walk, lru_trace, rle_decode); 68 covered
3. qwen36-35b-a3b: +2 (checked_range_sum, parse_duration); 70 covered
4. gemma4-e4b: +0 (nothing new); 70 covered
5. qwen3-coder-30b-a3b: +0 (nothing new); 70 covered
6. qwen35-9b: +0 (nothing new); 70 covered

## Incomplete models (not ranked)

None.

## Models

| model | gguf sha256 | architecture | CPU | generation hours |
| --- | --- | --- | --- | --- |
| gemma4-26b-a4b-iq3 | `3b7aec683e176e1d957d007e0fb590611d82aec4db358d99b7f9714b6bc7bfc2` | aarch64 | n/a | 8.2727 |
| gpt-oss-20b | `c27536640e410032865dc68781d80a08b98f8db5e93575919af8ccc0568aeb4f` | aarch64 | n/a | 5.2502 |
| qwen36-35b-a3b | `2be7ef1ed7e1af8b10d3829102cf9a6c2bd5ddb64d675b4ece23a60799403d43` | aarch64 | n/a | 4.914 |
| gemma4-e4b | `85a896a047553e842f25297ee5b031d64ff30147d9c4af17b1e4b394cd1fab87` | aarch64 | n/a | 4.4004 |
| qwen3-coder-30b-a3b | `d6b85d2b6633c55be3751848acc74fab40d28d93b27dabacd96ceabe10962057` | aarch64 | n/a | 7.1208 |
| qwen35-9b | `d784ce9eda1a5a7b51e8f705a9e6310844bf4f173654d115823c775fdea56d43` | aarch64 | n/a | 5.0498 |
