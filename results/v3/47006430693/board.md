# v3 board, run 47006430693

- sha: `07d639708485f26ca855d140b6573122393b3486`
- suite hash: `d600806e668dcfe3ab1c1698d7b5b2befdede83447f566bf79b6a9ca8cd5fef3` (matches catalog.json)
- evaluator hash: `0cba07402be4d9135c1d61db721bb2196145b9b3c92ade7623ded96889c111d4`
- hidden seed: `58339801374042974`
- llama.cpp: b12904-b7a59f3f5
- 42 tasks x 4 samples. Sample s0 is temperature 0; the rest are temperature 0.7.

Rates show the share, the count, and the Wilson 95% interval in brackets.

## Ranking

pass@4, then pass@1, then mean pass rate; neighbours compared with exact McNemar on per-task pass@4, alpha 0.05.

| # | model | configuration | pass@4 | pass@1 (temp 0) | mean pass rate | vs next |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | granite-4-2-8b | granite-4-2-8b / v3-whole-fn-1 / prefill / t0.7 p0.95 k40 m0.05 | 24% (10/42, 13-39) | 17% (7/42, 8-31) | 13% (22/168, 9-19) |  |

## pass@k

| model | pass@1 | pass@2 | pass@3 | pass@4 |
| --- | --- | --- | --- | --- |
| granite-4-2-8b | 17% (7/42, 8-31) | 19% (8/42, 10-33) | 21% (9/42, 12-36) | 24% (10/42, 13-39) |

## Cost and stops

| model | solved tasks | solved per generation hour | generated tokens per solved task | generated tokens per second | hit token cap | statuses |
| --- | --- | --- | --- | --- | --- | --- |
| granite-4-2-8b | 10 | 3.686 | 10739.5 | 11.0 | 33% (56/168, 27-41) | banned_construct 1, compile_error 64, pass 22, signature_mismatch 2, truncated 56, wrong_answer 23 |

## Columns

Each column below is one configuration (model, protocol, request path, sampler for samples 1 and up):

1. granite-4-2-8b: granite-4-2-8b / v3-whole-fn-1 / prefill / t0.7 p0.95 k40 m0.05

## Model x task (samples passed / samples run)

| task | granite-4-2-8b |
| --- | --- |
| accept_if_current | 1/4 |
| add_fractions | 0/4 |
| apply_inventory | 0/4 |
| apply_ledger | 0/4 |
| bit_runs | 4/4 |
| book_slots | 3/4 |
| checked_range_sum | 0/4 |
| clip_spans | 0/4 |
| column_align | 1/4 |
| compare_versions | 0/4 |
| decode_varint | 0/4 |
| eval_rpn | 0/4 |
| fnv1a64_hex | 3/4 |
| glob_match | 0/4 |
| grid_walk | 0/4 |
| hex_dump_line | 0/4 |
| interval_difference | 0/4 |
| kv_line | 0/4 |
| lru_trace | 1/4 |
| luhn_mixed | 0/4 |
| merge_events | 4/4 |
| pack_fields | 0/4 |
| parse_duration | 0/4 |
| parse_ipv4 | 0/4 |
| parse_roman | 0/4 |
| quote_brackets | 0/4 |
| retry_delay_ms | 1/4 |
| ring_ops | 0/4 |
| rle_decode | 0/4 |
| scale_round | 0/4 |
| spiral_order | 0/4 |
| split_fields | 0/4 |
| stack_machine | 0/4 |
| sum_money | 0/4 |
| time_add | 0/4 |
| to_base | 0/4 |
| tokenize | 0/4 |
| top_k_stable | 0/4 |
| undo_redo | 3/4 |
| unescape | 0/4 |
| window_dedupe | 1/4 |
| wrap_words | 0/4 |

## What each model adds (tasks solved at pass@4 by the row model and not by the column model)

| row adds over column | granite-4-2-8b |
| --- | --- |
| granite-4-2-8b | - |

Greedy order (each step takes the model that solves the most tasks not yet solved):

1. granite-4-2-8b: +10 (accept_if_current, bit_runs, book_slots, column_align, fnv1a64_hex, lru_trace, merge_events, retry_delay_ms, undo_redo, window_dedupe); 10 covered

## Incomplete models (not ranked)

None.

## Models

| model | gguf sha256 | architecture | CPU | generation hours |
| --- | --- | --- | --- | --- |
| granite-4-2-8b | `16a9369d0805f80b7377d25d87f937a90c05dc04ad79173a52001e42c9aab311` | x86_64 | AMD EPYC 9V45 96-Core Processor | 2.713 |
