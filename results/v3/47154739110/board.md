# v3 board, run 47154739110

- sha: `d5f74efac48baae834f8b8766c267bc3e053895c`
- suite hash: `8d97b88bce89cf9b022b16d1165febaec4dd02a9b6418a255b46f1352e528c17` (matches catalog.json)
- evaluator hash: `02fa3bf37f8e61419110a7efbebcb4d4a42359be1dd8724fd35a1b3dc5eb32ae`
- hidden seed: `2066419599697727917`
- llama.cpp: b12904-b7a59f3f5
- 83 tasks x 4 samples. Sample s0 is temperature 0; the rest are temperature 0.7.

Rates show the share, the count, and the Wilson 95% interval in brackets.

## Ranking

pass@4, then pass@1, then mean pass rate; neighbours compared with exact McNemar on per-task pass@4, alpha 0.05.

| # | model | configuration | pass@4 | pass@1 (temp 0) | mean pass rate | vs next |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | gemma4-26b-a4b | gemma4-26b-a4b / v3-whole-fn-1 / prefill / t1 p0.95 k64 m0 | 67% (56/83, 57-77) | 59% (49/83, 48-69) | 58% (192/332, 52-63) | separable from qwen3-coder-reap-25b-a3b (p=3e-06) |
| 2 | qwen3-coder-reap-25b-a3b | qwen3-coder-reap-25b-a3b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0 | 39% (32/83, 29-49) | 30% (25/83, 21-41) | 32% (105/332, 27-37) | separable from gemma4-e2b (p=0.00183) |
| 3 | gemma4-e2b | gemma4-e2b / v3-whole-fn-1 / prefill / t1 p0.95 k64 m0 | 24% (20/83, 16-34) | 14% (12/83, 8-24) | 16% (53/332, 12-20) | not separable from qwen3-8b (p=0.607) |
| 4 | qwen3-8b | qwen3-8b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0 | 20% (17/83, 13-30) | 19% (16/83, 12-29) | 15% (50/332, 12-19) |  |

## pass@k

| model | pass@1 | pass@2 | pass@3 | pass@4 |
| --- | --- | --- | --- | --- |
| gemma4-26b-a4b | 59% (49/83, 48-69) | 64% (53/83, 53-73) | 67% (56/83, 57-77) | 67% (56/83, 57-77) |
| qwen3-coder-reap-25b-a3b | 30% (25/83, 21-41) | 33% (27/83, 23-43) | 36% (30/83, 27-47) | 39% (32/83, 29-49) |
| gemma4-e2b | 14% (12/83, 8-24) | 18% (15/83, 11-28) | 20% (17/83, 13-30) | 24% (20/83, 16-34) |
| qwen3-8b | 19% (16/83, 12-29) | 19% (16/83, 12-29) | 19% (16/83, 12-29) | 20% (17/83, 13-30) |

## Cost and stops

| model | solved tasks | solved per generation hour | generated tokens per solved task | generated tokens per second | hit token cap | statuses |
| --- | --- | --- | --- | --- | --- | --- |
| gemma4-26b-a4b | 56 | 8.642 | 3103.2 | 7.45 | 15% (49/332, 11-19) | compile_error 18, pass 192, truncated 49, wrong_answer 73 |
| qwen3-coder-reap-25b-a3b | 32 | 4.935 | 4226.1 | 5.79 | 4% (14/332, 3-7) | compile_error 31, pass 105, truncated 14, wrong_answer 182 |
| gemma4-e2b | 20 | 8.06 | 11355.3 | 25.42 | 36% (118/332, 31-41) | compile_error 36, pass 53, truncated 118, wrong_answer 125 |
| qwen3-8b | 17 | 4.015 | 6863.9 | 7.66 | 3% (9/332, 1-5) | compile_error 85, pass 50, truncated 9, wrong_answer 188 |

## Columns

Each column below is one configuration (model, protocol, request path, sampler for samples 1 and up):

1. gemma4-26b-a4b: gemma4-26b-a4b / v3-whole-fn-1 / prefill / t1 p0.95 k64 m0
2. qwen3-coder-reap-25b-a3b: qwen3-coder-reap-25b-a3b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0
3. gemma4-e2b: gemma4-e2b / v3-whole-fn-1 / prefill / t1 p0.95 k64 m0
4. qwen3-8b: qwen3-8b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0

## Model x task (samples passed / samples run)

| task | gemma4-26b-a4b | qwen3-coder-reap-25b-a3b | gemma4-e2b | qwen3-8b |
| --- | --- | --- | --- | --- |
| accept_if_current | 4/4 | 4/4 | 4/4 | 0/4 |
| add_fractions | 0/4 | 0/4 | 0/4 | 0/4 |
| apply_inventory | 4/4 | 0/4 | 0/4 | 4/4 |
| apply_ledger | 4/4 | 3/4 | 0/4 | 0/4 |
| bank_transfers | 4/4 | 4/4 | 3/4 | 2/4 |
| batched_bench_row | 0/4 | 0/4 | 0/4 | 0/4 |
| bit_runs | 4/4 | 4/4 | 1/4 | 4/4 |
| book_slots | 4/4 | 4/4 | 3/4 | 4/4 |
| bracket_depths | 4/4 | 4/4 | 0/4 | 0/4 |
| checked_range_sum | 0/4 | 0/4 | 0/4 | 0/4 |
| clip_spans | 4/4 | 4/4 | 3/4 | 4/4 |
| column_align | 4/4 | 0/4 | 0/4 | 0/4 |
| compare_natural | 0/4 | 0/4 | 0/4 | 0/4 |
| compare_versions | 4/4 | 0/4 | 0/4 | 0/4 |
| crc8_bits | 4/4 | 0/4 | 0/4 | 0/4 |
| days_between | 4/4 | 4/4 | 1/4 | 0/4 |
| debounce_events | 4/4 | 4/4 | 1/4 | 4/4 |
| decode_base32 | 0/4 | 0/4 | 0/4 | 0/4 |
| decode_varint | 2/4 | 1/4 | 0/4 | 0/4 |
| dependency_order | 4/4 | 0/4 | 0/4 | 0/4 |
| diff_runs | 4/4 | 0/4 | 0/4 | 0/4 |
| digit_sum_base | 4/4 | 4/4 | 4/4 | 1/4 |
| elevator_plan | 3/4 | 0/4 | 0/4 | 0/4 |
| eval_rpn | 3/4 | 0/4 | 0/4 | 0/4 |
| expand_ranges | 3/4 | 0/4 | 0/4 | 0/4 |
| find_balanced | 3/4 | 4/4 | 0/4 | 0/4 |
| fixed_mul | 4/4 | 0/4 | 0/4 | 0/4 |
| floor_mean_stats | 4/4 | 4/4 | 2/4 | 0/4 |
| fnv1a64_hex | 4/4 | 4/4 | 4/4 | 4/4 |
| glob_match | 4/4 | 0/4 | 0/4 | 0/4 |
| gnu_time_block | 0/4 | 0/4 | 0/4 | 0/4 |
| gray_code | 4/4 | 0/4 | 0/4 | 0/4 |
| grid_walk | 0/4 | 2/4 | 0/4 | 0/4 |
| hex_dump_line | 0/4 | 0/4 | 0/4 | 0/4 |
| interp_table | 0/4 | 0/4 | 0/4 | 0/4 |
| interval_difference | 3/4 | 1/4 | 0/4 | 0/4 |
| join_path | 0/4 | 0/4 | 0/4 | 0/4 |
| kv_line | 0/4 | 0/4 | 0/4 | 0/4 |
| llama_timing_line | 0/4 | 0/4 | 0/4 | 0/4 |
| lru_trace | 0/4 | 0/4 | 0/4 | 3/4 |
| luhn_mixed | 2/4 | 1/4 | 0/4 | 1/4 |
| mask_secret | 4/4 | 0/4 | 0/4 | 0/4 |
| merge_events | 4/4 | 4/4 | 4/4 | 2/4 |
| metrics_record | 0/4 | 0/4 | 0/4 | 0/4 |
| mod_pow_checked | 1/4 | 0/4 | 4/4 | 0/4 |
| pack_fields | 4/4 | 4/4 | 1/4 | 0/4 |
| pack_rgb565 | 4/4 | 4/4 | 4/4 | 4/4 |
| parse_cidr | 0/4 | 0/4 | 0/4 | 0/4 |
| parse_cron_field | 0/4 | 0/4 | 0/4 | 0/4 |
| parse_duration | 0/4 | 0/4 | 0/4 | 0/4 |
| parse_query | 4/4 | 0/4 | 0/4 | 0/4 |
| parse_roman | 0/4 | 0/4 | 0/4 | 0/4 |
| parse_semver | 3/4 | 0/4 | 0/4 | 0/4 |
| parse_size | 1/4 | 0/4 | 0/4 | 0/4 |
| popcount_ranges | 3/4 | 0/4 | 0/4 | 0/4 |
| proc_mem_line | 0/4 | 0/4 | 0/4 | 0/4 |
| quote_brackets | 4/4 | 3/4 | 0/4 | 0/4 |
| rate_limiter | 4/4 | 0/4 | 0/4 | 3/4 |
| retry_delay_ms | 4/4 | 4/4 | 2/4 | 0/4 |
| ring_ops | 4/4 | 0/4 | 0/4 | 0/4 |
| rle_decode | 1/4 | 4/4 | 0/4 | 0/4 |
| rotate_outer_ring | 1/4 | 0/4 | 0/4 | 0/4 |
| round_to_multiple | 1/4 | 0/4 | 0/4 | 0/4 |
| rustc_diag_header | 0/4 | 0/4 | 0/4 | 0/4 |
| scale_round | 0/4 | 0/4 | 0/4 | 1/4 |
| seat_groups | 4/4 | 0/4 | 0/4 | 0/4 |
| sliding_max | 0/4 | 4/4 | 0/4 | 0/4 |
| spiral_order | 4/4 | 1/4 | 0/4 | 0/4 |
| split_fields | 2/4 | 0/4 | 0/4 | 0/4 |
| stack_machine | 4/4 | 4/4 | 1/4 | 0/4 |
| strip_comments | 4/4 | 4/4 | 0/4 | 0/4 |
| sum_money | 0/4 | 0/4 | 0/4 | 0/4 |
| text_cursor | 4/4 | 3/4 | 1/4 | 0/4 |
| time_add | 0/4 | 0/4 | 0/4 | 0/4 |
| title_case | 0/4 | 0/4 | 0/4 | 0/4 |
| to_base | 3/4 | 1/4 | 0/4 | 0/4 |
| tokenize | 0/4 | 0/4 | 0/4 | 0/4 |
| top_k_stable | 4/4 | 4/4 | 4/4 | 0/4 |
| undo_redo | 4/4 | 4/4 | 3/4 | 4/4 |
| unescape | 2/4 | 0/4 | 0/4 | 0/4 |
| vending_change | 3/4 | 0/4 | 0/4 | 1/4 |
| window_dedupe | 4/4 | 1/4 | 3/4 | 4/4 |
| wrap_words | 0/4 | 0/4 | 0/4 | 0/4 |

## What each model adds (tasks solved at pass@4 by the row model and not by the column model)

| row adds over column | gemma4-26b-a4b | qwen3-coder-reap-25b-a3b | gemma4-e2b | qwen3-8b |
| --- | --- | --- | --- | --- |
| gemma4-26b-a4b | - | 26 | 36 | 41 |
| qwen3-coder-reap-25b-a3b | 2 | - | 13 | 20 |
| gemma4-e2b | 0 | 1 | - | 9 |
| qwen3-8b | 2 | 5 | 6 | - |

Greedy order (each step takes the model that solves the most tasks not yet solved):

1. gemma4-26b-a4b: +56 (accept_if_current, apply_inventory, apply_ledger, bank_transfers, bit_runs, book_slots, bracket_depths, clip_spans, column_align, compare_versions, crc8_bits, days_between, debounce_events, decode_varint, dependency_order, diff_runs, digit_sum_base, elevator_plan, eval_rpn, expand_ranges, find_balanced, fixed_mul, floor_mean_stats, fnv1a64_hex, glob_match, gray_code, interval_difference, luhn_mixed, mask_secret, merge_events, mod_pow_checked, pack_fields, pack_rgb565, parse_query, parse_semver, parse_size, popcount_ranges, quote_brackets, rate_limiter, retry_delay_ms, ring_ops, rle_decode, rotate_outer_ring, round_to_multiple, seat_groups, spiral_order, split_fields, stack_machine, strip_comments, text_cursor, to_base, top_k_stable, undo_redo, unescape, vending_change, window_dedupe); 56 covered
2. qwen3-coder-reap-25b-a3b: +2 (grid_walk, sliding_max); 58 covered
3. qwen3-8b: +2 (lru_trace, scale_round); 60 covered
4. gemma4-e2b: +0 (nothing new); 60 covered

## Incomplete models (not ranked)

None.

## Models

| model | gguf sha256 | architecture | CPU | generation hours |
| --- | --- | --- | --- | --- |
| gemma4-26b-a4b | `811882f6df81c8ea204a5d382f196d6bd601245091786912d4c70df41cdfa052` | aarch64 | n/a | 6.4797 |
| qwen3-coder-reap-25b-a3b | `2fd2517e69893c1118b5a4b980b72b7a4de7470d9a956f0401134f724f50fe15` | aarch64 | n/a | 6.4845 |
| gemma4-e2b | `740185b21d22ceb83a11c3aa62ad5842ef32c70f6096d756bbee85a1e4ec34b8` | aarch64 | n/a | 2.4814 |
| qwen3-8b | `120307ba529eb2439d6c430d94104dabd578497bc7bfe7e322b5d9933b449bd4` | aarch64 | n/a | 4.2338 |
