# v3 board, run 46957403166

- sha: `fc062a4e2e0c7d5a534a41c125e1b51cb0d2ff46`
- suite hash: `d600806e668dcfe3ab1c1698d7b5b2befdede83447f566bf79b6a9ca8cd5fef3` (matches catalog.json)
- evaluator hash: `180c1e801cf474e1f951bf5dc7028f29375e2e5d5bb469a09fcd5f872171dfe4`
- hidden seed: `6291733278547347870`
- llama.cpp: b12904-b7a59f3f5
- 42 tasks x 4 samples. Sample s0 is temperature 0; the rest are temperature 0.7.

Rates show the share, the count, and the Wilson 95% interval in brackets.

## Ranking

pass@4, then pass@1, then mean pass rate; neighbours compared with exact McNemar on per-task pass@4, alpha 0.05.

| # | model | configuration | pass@4 | pass@1 (temp 0) | mean pass rate | vs next |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | gpt-oss-20b | gpt-oss-20b / v3-whole-fn-1 / chat / t1 p1 k0 m0 | 71% (30/42, 56-83) | 40% (17/42, 27-56) | 41% (69/168, 34-49) | separable from qwen35-9b (p=0.00131) |
| 2 | qwen35-9b | qwen35-9b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0 | 38% (16/42, 25-53) | 29% (12/42, 17-44) | 24% (40/168, 18-31) |  |

## pass@k

| model | pass@1 | pass@2 | pass@3 | pass@4 |
| --- | --- | --- | --- | --- |
| gpt-oss-20b | 40% (17/42, 27-56) | 52% (22/42, 38-67) | 62% (26/42, 47-75) | 71% (30/42, 56-83) |
| qwen35-9b | 29% (12/42, 17-44) | 38% (16/42, 25-53) | 38% (16/42, 25-53) | 38% (16/42, 25-53) |

## Cost and stops

| model | solved tasks | solved per generation hour | generated tokens per solved task | generated tokens per second | hit token cap | statuses |
| --- | --- | --- | --- | --- | --- | --- |
| gpt-oss-20b | 30 | 15.068 | 2881.4 | 12.06 | 2% (4/168, 1-6) | banned_construct 1, compile_error 29, extraction_failed 2, pass 69, truncated 4, wrong_answer 63 |
| qwen35-9b | 16 | 8.661 | 4561.0 | 10.97 | 8% (13/168, 5-13) | banned_construct 1, compile_error 40, pass 40, signature_mismatch 1, truncated 13, wrong_answer 73 |

## Columns

Each column below is one configuration (model, protocol, request path, sampler for samples 1 and up):

1. gpt-oss-20b: gpt-oss-20b / v3-whole-fn-1 / chat / t1 p1 k0 m0
2. qwen35-9b: qwen35-9b / v3-whole-fn-1 / prefill / t0.7 p0.8 k20 m0

## Model x task (samples passed / samples run)

| task | gpt-oss-20b | qwen35-9b |
| --- | --- | --- |
| accept_if_current | 4/4 | 4/4 |
| add_fractions | 2/4 | 0/4 |
| apply_inventory | 4/4 | 4/4 |
| apply_ledger | 0/4 | 4/4 |
| bit_runs | 0/4 | 2/4 |
| book_slots | 3/4 | 2/4 |
| checked_range_sum | 0/4 | 0/4 |
| clip_spans | 1/4 | 0/4 |
| column_align | 4/4 | 3/4 |
| compare_versions | 0/4 | 0/4 |
| decode_varint | 2/4 | 0/4 |
| eval_rpn | 1/4 | 0/4 |
| fnv1a64_hex | 4/4 | 4/4 |
| glob_match | 2/4 | 0/4 |
| grid_walk | 2/4 | 0/4 |
| hex_dump_line | 1/4 | 0/4 |
| interval_difference | 1/4 | 0/4 |
| kv_line | 0/4 | 0/4 |
| lru_trace | 1/4 | 0/4 |
| luhn_mixed | 0/4 | 0/4 |
| merge_events | 2/4 | 0/4 |
| pack_fields | 2/4 | 0/4 |
| parse_duration | 1/4 | 0/4 |
| parse_ipv4 | 3/4 | 2/4 |
| parse_roman | 2/4 | 0/4 |
| quote_brackets | 2/4 | 2/4 |
| retry_delay_ms | 3/4 | 2/4 |
| ring_ops | 3/4 | 0/4 |
| rle_decode | 0/4 | 0/4 |
| scale_round | 3/4 | 1/4 |
| spiral_order | 0/4 | 0/4 |
| split_fields | 0/4 | 0/4 |
| stack_machine | 3/4 | 0/4 |
| sum_money | 0/4 | 0/4 |
| time_add | 0/4 | 0/4 |
| to_base | 1/4 | 0/4 |
| tokenize | 0/4 | 0/4 |
| top_k_stable | 1/4 | 2/4 |
| undo_redo | 4/4 | 3/4 |
| unescape | 3/4 | 1/4 |
| window_dedupe | 3/4 | 3/4 |
| wrap_words | 1/4 | 1/4 |

## What each model adds (tasks solved at pass@4 by the row model and not by the column model)

| row adds over column | gpt-oss-20b | qwen35-9b |
| --- | --- | --- |
| gpt-oss-20b | - | 16 |
| qwen35-9b | 2 | - |

Greedy order (each step takes the model that solves the most tasks not yet solved):

1. gpt-oss-20b: +30 (accept_if_current, add_fractions, apply_inventory, book_slots, clip_spans, column_align, decode_varint, eval_rpn, fnv1a64_hex, glob_match, grid_walk, hex_dump_line, interval_difference, lru_trace, merge_events, pack_fields, parse_duration, parse_ipv4, parse_roman, quote_brackets, retry_delay_ms, ring_ops, scale_round, stack_machine, to_base, top_k_stable, undo_redo, unescape, window_dedupe, wrap_words); 30 covered
2. qwen35-9b: +2 (apply_ledger, bit_runs); 32 covered

## Incomplete models (not ranked)

- **qwen3-coder-reap-25b-a3b** (missing 168)
  - missing grade qwen3-coder-reap-25b-a3b/accept_if_current/s0
  - missing grade qwen3-coder-reap-25b-a3b/accept_if_current/s1
  - missing grade qwen3-coder-reap-25b-a3b/accept_if_current/s2
  - missing grade qwen3-coder-reap-25b-a3b/accept_if_current/s3
  - missing grade qwen3-coder-reap-25b-a3b/add_fractions/s0
  - missing grade qwen3-coder-reap-25b-a3b/add_fractions/s1
  - missing grade qwen3-coder-reap-25b-a3b/add_fractions/s2
  - missing grade qwen3-coder-reap-25b-a3b/add_fractions/s3
- **qwen36-35b-a3b** (missing 168)
  - missing grade qwen36-35b-a3b/accept_if_current/s0
  - missing grade qwen36-35b-a3b/accept_if_current/s1
  - missing grade qwen36-35b-a3b/accept_if_current/s2
  - missing grade qwen36-35b-a3b/accept_if_current/s3
  - missing grade qwen36-35b-a3b/add_fractions/s0
  - missing grade qwen36-35b-a3b/add_fractions/s1
  - missing grade qwen36-35b-a3b/add_fractions/s2
  - missing grade qwen36-35b-a3b/add_fractions/s3
- **qwen3-coder-30b-a3b** (missing 168)
  - missing grade qwen3-coder-30b-a3b/accept_if_current/s0
  - missing grade qwen3-coder-30b-a3b/accept_if_current/s1
  - missing grade qwen3-coder-30b-a3b/accept_if_current/s2
  - missing grade qwen3-coder-30b-a3b/accept_if_current/s3
  - missing grade qwen3-coder-30b-a3b/add_fractions/s0
  - missing grade qwen3-coder-30b-a3b/add_fractions/s1
  - missing grade qwen3-coder-30b-a3b/add_fractions/s2
  - missing grade qwen3-coder-30b-a3b/add_fractions/s3
- **gemma4-26b-a4b-iq3** (missing 168)
  - missing grade gemma4-26b-a4b-iq3/accept_if_current/s0
  - missing grade gemma4-26b-a4b-iq3/accept_if_current/s1
  - missing grade gemma4-26b-a4b-iq3/accept_if_current/s2
  - missing grade gemma4-26b-a4b-iq3/accept_if_current/s3
  - missing grade gemma4-26b-a4b-iq3/add_fractions/s0
  - missing grade gemma4-26b-a4b-iq3/add_fractions/s1
  - missing grade gemma4-26b-a4b-iq3/add_fractions/s2
  - missing grade gemma4-26b-a4b-iq3/add_fractions/s3
- **gemma4-12b** (missing 168)
  - missing grade gemma4-12b/accept_if_current/s0
  - missing grade gemma4-12b/accept_if_current/s1
  - missing grade gemma4-12b/accept_if_current/s2
  - missing grade gemma4-12b/accept_if_current/s3
  - missing grade gemma4-12b/add_fractions/s0
  - missing grade gemma4-12b/add_fractions/s1
  - missing grade gemma4-12b/add_fractions/s2
  - missing grade gemma4-12b/add_fractions/s3

## Models

| model | gguf sha256 | architecture | CPU | generation hours |
| --- | --- | --- | --- | --- |
| gpt-oss-20b | `c27536640e410032865dc68781d80a08b98f8db5e93575919af8ccc0568aeb4f` | aarch64 | n/a | 1.991 |
| qwen3-coder-reap-25b-a3b | `n/a` | n/a | n/a | n/a |
| qwen36-35b-a3b | `n/a` | n/a | n/a | n/a |
| qwen3-coder-30b-a3b | `n/a` | n/a | n/a | n/a |
| gemma4-26b-a4b-iq3 | `n/a` | n/a | n/a | n/a |
| gemma4-12b | `n/a` | n/a | n/a | n/a |
| qwen35-9b | `d784ce9eda1a5a7b51e8f705a9e6310844bf4f173654d115823c775fdea56d43` | aarch64 | n/a | 1.8474 |
