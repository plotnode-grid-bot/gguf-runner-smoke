# v3 board, run 46986055344

- sha: `024b4ad4387f57c8888ed9be78e080520fb036ed`
- suite hash: `d600806e668dcfe3ab1c1698d7b5b2befdede83447f566bf79b6a9ca8cd5fef3` (matches catalog.json)
- evaluator hash: `0cba07402be4d9135c1d61db721bb2196145b9b3c92ade7623ded96889c111d4`
- hidden seed: `1638101323712009438`
- llama.cpp: b12904-b7a59f3f5
- 42 tasks x 4 samples. Sample s0 is temperature 0; the rest are temperature 0.7.

Rates show the share, the count, and the Wilson 95% interval in brackets.

## Ranking

pass@4, then pass@1, then mean pass rate; neighbours compared with exact McNemar on per-task pass@4, alpha 0.05.

| # | model | configuration | pass@4 | pass@1 (temp 0) | mean pass rate | vs next |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | deepseek-coder-6.7b | deepseek-coder-6.7b / v3-whole-fn-1 / prefill / t0.7 p0.95 k40 m0.05 | 12% (5/42, 5-25) | 7% (3/42, 2-19) | 5% (9/168, 3-10) |  |

## pass@k

| model | pass@1 | pass@2 | pass@3 | pass@4 |
| --- | --- | --- | --- | --- |
| deepseek-coder-6.7b | 7% (3/42, 2-19) | 7% (3/42, 2-19) | 10% (4/42, 4-22) | 12% (5/42, 5-25) |

## Cost and stops

| model | solved tasks | solved per generation hour | generated tokens per solved task | generated tokens per second | hit token cap | statuses |
| --- | --- | --- | --- | --- | --- | --- |
| deepseek-coder-6.7b | 5 | 2.799 | 9779.8 | 7.6 | 1% (2/168, 0-4) | banned_construct 1, compile_error 88, pass 9, signature_mismatch 2, truncated 2, wrong_answer 66 |

## Columns

Each column below is one configuration (model, protocol, request path, sampler for samples 1 and up):

1. deepseek-coder-6.7b: deepseek-coder-6.7b / v3-whole-fn-1 / prefill / t0.7 p0.95 k40 m0.05

## Model x task (samples passed / samples run)

| task | deepseek-coder-6.7b |
| --- | --- |
| accept_if_current | 4/4 |
| add_fractions | 0/4 |
| apply_inventory | 0/4 |
| apply_ledger | 0/4 |
| bit_runs | 1/4 |
| book_slots | 1/4 |
| checked_range_sum | 0/4 |
| clip_spans | 0/4 |
| column_align | 0/4 |
| compare_versions | 0/4 |
| decode_varint | 0/4 |
| eval_rpn | 0/4 |
| fnv1a64_hex | 0/4 |
| glob_match | 0/4 |
| grid_walk | 0/4 |
| hex_dump_line | 0/4 |
| interval_difference | 0/4 |
| kv_line | 0/4 |
| lru_trace | 0/4 |
| luhn_mixed | 0/4 |
| merge_events | 0/4 |
| pack_fields | 0/4 |
| parse_duration | 0/4 |
| parse_ipv4 | 0/4 |
| parse_roman | 0/4 |
| quote_brackets | 0/4 |
| retry_delay_ms | 0/4 |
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
| undo_redo | 2/4 |
| unescape | 0/4 |
| window_dedupe | 1/4 |
| wrap_words | 0/4 |

## What each model adds (tasks solved at pass@4 by the row model and not by the column model)

| row adds over column | deepseek-coder-6.7b |
| --- | --- |
| deepseek-coder-6.7b | - |

Greedy order (each step takes the model that solves the most tasks not yet solved):

1. deepseek-coder-6.7b: +5 (accept_if_current, bit_runs, book_slots, undo_redo, window_dedupe); 5 covered

## Incomplete models (not ranked)

None.

## Models

| model | gguf sha256 | architecture | CPU | generation hours |
| --- | --- | --- | --- | --- |
| deepseek-coder-6.7b | `92da6238854f2fa902d8b2ad79d548536af1d3ab06821f323bd5bbcea2013276` | aarch64 | n/a | 1.7865 |
