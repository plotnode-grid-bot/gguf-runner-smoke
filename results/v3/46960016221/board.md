# v3 board, run 46960016221

- sha: `8aae9939257c5dbc5d7d1d2747a4d79951276edc`
- suite hash: `d600806e668dcfe3ab1c1698d7b5b2befdede83447f566bf79b6a9ca8cd5fef3` (matches catalog.json)
- evaluator hash: `180c1e801cf474e1f951bf5dc7028f29375e2e5d5bb469a09fcd5f872171dfe4`
- hidden seed: `2687031352573168957`
- llama.cpp: b12904-b7a59f3f5
- 42 tasks x 4 samples. Sample s0 is temperature 0; the rest are temperature 0.7.

Rates show the share, the count, and the Wilson 95% interval in brackets.

## Ranking

pass@4, then pass@1, then mean pass rate; neighbours compared with exact McNemar on per-task pass@4, alpha 0.05.

| # | model | configuration | pass@4 | pass@1 (temp 0) | mean pass rate | vs next |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | qwen35-9b | qwen35-9b / v3-body-only-1 / prefill / t0.7 p0.8 k20 m0 | 29% (12/42, 17-44) | 24% (10/42, 13-39) | 20% (33/168, 14-26) |  |

## pass@k

| model | pass@1 | pass@2 | pass@3 | pass@4 |
| --- | --- | --- | --- | --- |
| qwen35-9b | 24% (10/42, 13-39) | 26% (11/42, 15-41) | 26% (11/42, 15-41) | 29% (12/42, 17-44) |

## Cost and stops

| model | solved tasks | solved per generation hour | generated tokens per solved task | generated tokens per second | hit token cap | statuses |
| --- | --- | --- | --- | --- | --- | --- |
| qwen35-9b | 12 | 6.417 | 6233.4 | 11.11 | 10% (16/168, 6-15) | compile_error 48, pass 33, truncated 16, wrong_answer 71 |

## Columns

Each column below is one configuration (model, protocol, request path, sampler for samples 1 and up):

1. qwen35-9b: qwen35-9b / v3-body-only-1 / prefill / t0.7 p0.8 k20 m0

## Model x task (samples passed / samples run)

| task | qwen35-9b |
| --- | --- |
| accept_if_current | 4/4 |
| add_fractions | 0/4 |
| apply_inventory | 4/4 |
| apply_ledger | 0/4 |
| bit_runs | 0/4 |
| book_slots | 3/4 |
| checked_range_sum | 0/4 |
| clip_spans | 3/4 |
| column_align | 0/4 |
| compare_versions | 0/4 |
| decode_varint | 0/4 |
| eval_rpn | 0/4 |
| fnv1a64_hex | 4/4 |
| glob_match | 0/4 |
| grid_walk | 2/4 |
| hex_dump_line | 1/4 |
| interval_difference | 0/4 |
| kv_line | 0/4 |
| lru_trace | 0/4 |
| luhn_mixed | 0/4 |
| merge_events | 0/4 |
| pack_fields | 1/4 |
| parse_duration | 0/4 |
| parse_ipv4 | 0/4 |
| parse_roman | 0/4 |
| quote_brackets | 0/4 |
| retry_delay_ms | 0/4 |
| ring_ops | 0/4 |
| rle_decode | 1/4 |
| scale_round | 0/4 |
| spiral_order | 0/4 |
| split_fields | 0/4 |
| stack_machine | 0/4 |
| sum_money | 0/4 |
| time_add | 0/4 |
| to_base | 0/4 |
| tokenize | 0/4 |
| top_k_stable | 2/4 |
| undo_redo | 4/4 |
| unescape | 0/4 |
| window_dedupe | 4/4 |
| wrap_words | 0/4 |

## What each model adds (tasks solved at pass@4 by the row model and not by the column model)

| row adds over column | qwen35-9b |
| --- | --- |
| qwen35-9b | - |

Greedy order (each step takes the model that solves the most tasks not yet solved):

1. qwen35-9b: +12 (accept_if_current, apply_inventory, book_slots, clip_spans, fnv1a64_hex, grid_walk, hex_dump_line, pack_fields, rle_decode, top_k_stable, undo_redo, window_dedupe); 12 covered

## Incomplete models (not ranked)

None.

## Models

| model | gguf sha256 | architecture | CPU | generation hours |
| --- | --- | --- | --- | --- |
| qwen35-9b | `d784ce9eda1a5a7b51e8f705a9e6310844bf4f173654d115823c775fdea56d43` | aarch64 | n/a | 1.8701 |
