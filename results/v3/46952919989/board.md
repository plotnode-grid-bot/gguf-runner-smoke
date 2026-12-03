# v3 board, run 46952919989

- sha: `04fa1e5c4e2211fd604c1cb3d2e6b5eabd453941`
- suite hash: `d600806e668dcfe3ab1c1698d7b5b2befdede83447f566bf79b6a9ca8cd5fef3` (matches catalog.json)
- evaluator hash: `180c1e801cf474e1f951bf5dc7028f29375e2e5d5bb469a09fcd5f872171dfe4`
- hidden seed: `5620805888682154442`
- llama.cpp: b12904-b7a59f3f5
- 42 tasks x 4 samples. Sample s0 is temperature 0; the rest are temperature 0.7.

Rates show the share, the count, and the Wilson 95% interval in brackets.

## Ranking

pass@4, then pass@1, then mean pass rate; neighbours compared with exact McNemar on per-task pass@4, alpha 0.05.

| # | model | pass@4 | pass@1 (temp 0) | mean pass rate | vs next |
| --- | --- | --- | --- | --- | --- |
| 1 | gemma4-e4b | 43% (18/42, 29-58) | 33% (14/42, 21-48) | 32% (54/168, 26-40) | not separable from qwen35-9b (p=0.791) |
| 2 | qwen35-9b | 38% (16/42, 25-53) | 26% (11/42, 15-41) | 21% (36/168, 16-28) | not separable from gemma4-e2b (p=0.344) |
| 3 | gemma4-e2b | 29% (12/42, 17-44) | 19% (8/42, 10-33) | 19% (32/168, 14-26) | not separable from qwen3-8b (p=1) |
| 4 | qwen3-8b | 26% (11/42, 15-41) | 14% (6/42, 7-28) | 18% (30/168, 13-24) | not separable from ornith-1-5-9b (p=0.727) |
| 5 | ornith-1-5-9b | 21% (9/42, 12-36) | 17% (7/42, 8-31) | 13% (22/168, 9-19) |  |

## pass@k

| model | pass@1 | pass@2 | pass@3 | pass@4 |
| --- | --- | --- | --- | --- |
| gemma4-e4b | 33% (14/42, 21-48) | 33% (14/42, 21-48) | 40% (17/42, 27-56) | 43% (18/42, 29-58) |
| qwen35-9b | 26% (11/42, 15-41) | 33% (14/42, 21-48) | 38% (16/42, 25-53) | 38% (16/42, 25-53) |
| gemma4-e2b | 19% (8/42, 10-33) | 24% (10/42, 13-39) | 29% (12/42, 17-44) | 29% (12/42, 17-44) |
| qwen3-8b | 14% (6/42, 7-28) | 19% (8/42, 10-33) | 24% (10/42, 13-39) | 26% (11/42, 15-41) |
| ornith-1-5-9b | 17% (7/42, 8-31) | 21% (9/42, 12-36) | 21% (9/42, 12-36) | 21% (9/42, 12-36) |

## Cost and stops

| model | solved tasks | solved per generation hour | generated tokens per solved task | hit token cap | statuses |
| --- | --- | --- | --- | --- | --- |
| gemma4-e4b | 18 | 14.694 | 5626.9 | 17% (29/168, 12-24) | compile_error 18, pass 54, truncated 29, wrong_answer 67 |
| qwen35-9b | 16 | 5.969 | 4825.1 | 12% (20/168, 8-18) | banned_construct 1, compile_error 37, pass 36, truncated 20, wrong_answer 74 |
| gemma4-e2b | 12 | 11.804 | 8967.2 | 27% (45/168, 21-34) | banned_construct 2, compile_error 19, pass 32, truncated 45, wrong_answer 70 |
| qwen3-8b | 11 | 5.477 | 4727.4 | 1% (1/168, 0-3) | compile_error 44, pass 30, truncated 1, wrong_answer 93 |
| ornith-1-5-9b | 9 | 3.793 | 6424.2 | 2% (3/168, 1-5) | compile_error 69, pass 22, truncated 3, wrong_answer 74 |

## Model x task (samples passed / samples run)

| task | gemma4-e4b | qwen35-9b | gemma4-e2b | qwen3-8b | ornith-1-5-9b |
| --- | --- | --- | --- | --- | --- |
| accept_if_current | 4/4 | 4/4 | 4/4 | 1/4 | 4/4 |
| add_fractions | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| apply_inventory | 0/4 | 4/4 | 0/4 | 4/4 | 0/4 |
| apply_ledger | 0/4 | 2/4 | 0/4 | 0/4 | 0/4 |
| bit_runs | 2/4 | 3/4 | 1/4 | 4/4 | 0/4 |
| book_slots | 2/4 | 4/4 | 3/4 | 3/4 | 1/4 |
| checked_range_sum | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| clip_spans | 3/4 | 0/4 | 3/4 | 2/4 | 2/4 |
| column_align | 1/4 | 0/4 | 0/4 | 0/4 | 1/4 |
| compare_versions | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| decode_varint | 1/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| eval_rpn | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| fnv1a64_hex | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| glob_match | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| grid_walk | 0/4 | 1/4 | 0/4 | 0/4 | 0/4 |
| hex_dump_line | 0/4 | 1/4 | 0/4 | 0/4 | 0/4 |
| interval_difference | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| kv_line | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| lru_trace | 0/4 | 0/4 | 0/4 | 1/4 | 0/4 |
| luhn_mixed | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| merge_events | 4/4 | 0/4 | 4/4 | 2/4 | 0/4 |
| pack_fields | 4/4 | 0/4 | 1/4 | 0/4 | 0/4 |
| parse_duration | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| parse_ipv4 | 4/4 | 1/4 | 1/4 | 1/4 | 0/4 |
| parse_roman | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| quote_brackets | 4/4 | 1/4 | 0/4 | 0/4 | 0/4 |
| retry_delay_ms | 3/4 | 3/4 | 3/4 | 0/4 | 0/4 |
| ring_ops | 4/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| rle_decode | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| scale_round | 2/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| spiral_order | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| split_fields | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| stack_machine | 2/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| sum_money | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| time_add | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| to_base | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| tokenize | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| top_k_stable | 2/4 | 1/4 | 4/4 | 0/4 | 2/4 |
| undo_redo | 4/4 | 3/4 | 3/4 | 4/4 | 3/4 |
| unescape | 0/4 | 1/4 | 0/4 | 0/4 | 0/4 |
| window_dedupe | 4/4 | 1/4 | 1/4 | 4/4 | 2/4 |
| wrap_words | 0/4 | 2/4 | 0/4 | 0/4 | 3/4 |

## What each model adds (tasks solved at pass@4 by the row model and not by the column model)

| row adds over column | gemma4-e4b | qwen35-9b | gemma4-e2b | qwen3-8b | ornith-1-5-9b |
| --- | --- | --- | --- | --- | --- |
| gemma4-e4b | - | 8 | 6 | 9 | 10 |
| qwen35-9b | 6 | - | 7 | 8 | 9 |
| gemma4-e2b | 0 | 3 | - | 3 | 5 |
| qwen3-8b | 2 | 3 | 2 | - | 5 |
| ornith-1-5-9b | 1 | 2 | 2 | 3 | - |

Greedy order (each step takes the model that solves the most tasks not yet solved):

1. gemma4-e4b: +18 (accept_if_current, bit_runs, book_slots, clip_spans, column_align, decode_varint, fnv1a64_hex, merge_events, pack_fields, parse_ipv4, quote_brackets, retry_delay_ms, ring_ops, scale_round, stack_machine, top_k_stable, undo_redo, window_dedupe); 18 covered
2. qwen35-9b: +6 (apply_inventory, apply_ledger, grid_walk, hex_dump_line, unescape, wrap_words); 24 covered
3. qwen3-8b: +1 (lru_trace); 25 covered
4. gemma4-e2b: +0 (nothing new); 25 covered
5. ornith-1-5-9b: +0 (nothing new); 25 covered

## Incomplete models (not ranked)

- **granite-4-2-8b** (banned_construct 2, compile_error 52, infra 40, pass 16, truncated 45, wrong_answer 13)
  - infra granite-4-2-8b/stack_machine/s0: generation failed (stop_reason error)
  - infra granite-4-2-8b/stack_machine/s1: generation failed (stop_reason error)
  - infra granite-4-2-8b/stack_machine/s2: generation failed (stop_reason error)
  - infra granite-4-2-8b/stack_machine/s3: generation failed (stop_reason error)
  - infra granite-4-2-8b/sum_money/s0: generation failed (stop_reason error)
  - infra granite-4-2-8b/sum_money/s1: generation failed (stop_reason error)
  - infra granite-4-2-8b/sum_money/s2: generation failed (stop_reason error)
  - infra granite-4-2-8b/sum_money/s3: generation failed (stop_reason error)
- **deepseek-coder-6.7b** (missing 168)
  - missing grade deepseek-coder-6.7b/accept_if_current/s0
  - missing grade deepseek-coder-6.7b/accept_if_current/s1
  - missing grade deepseek-coder-6.7b/accept_if_current/s2
  - missing grade deepseek-coder-6.7b/accept_if_current/s3
  - missing grade deepseek-coder-6.7b/add_fractions/s0
  - missing grade deepseek-coder-6.7b/add_fractions/s1
  - missing grade deepseek-coder-6.7b/add_fractions/s2
  - missing grade deepseek-coder-6.7b/add_fractions/s3
- **qwen35-4b** (compile_error 51, infra 1, pass 19, truncated 22, wrong_answer 75)
  - infra qwen35-4b/decode_varint/s1: evaluator error: InfraError: judge output unusable in public mode: counts exceed cases run

## Models

| model | gguf sha256 | CPU | generation hours |
| --- | --- | --- | --- |
| qwen35-9b | `d784ce9eda1a5a7b51e8f705a9e6310844bf4f173654d115823c775fdea56d43` | Intel(R) Xeon(R) 6975P-C | 2.6805 |
| ornith-1-5-9b | `70c112196e0b7023803c9762752e46d29e612a92c83f995bc3ba1ceb07e8fab6` | INTEL(R) XEON(R) PLATINUM 8573C | 2.3726 |
| qwen3-8b | `120307ba529eb2439d6c430d94104dabd578497bc7bfe7e322b5d9933b449bd4` | AMD EPYC 9V74 80-Core Processor | 2.0084 |
| granite-4-2-8b | `16a9369d0805f80b7377d25d87f937a90c05dc04ad79173a52001e42c9aab311` | AMD EPYC 7763 64-Core Processor | 4.7928 |
| gemma4-e4b | `85a896a047553e842f25297ee5b031d64ff30147d9c4af17b1e4b394cd1fab87` | AMD EPYC 9V45 96-Core Processor | 1.225 |
| deepseek-coder-6.7b | `n/a` | n/a | n/a |
| qwen35-4b | `13c16f426047e2de38cd075bdade4a7bcbc8c774384876f677740cda65f8a983` | AMD EPYC 9V74 80-Core Processor | 1.6975 |
| gemma4-e2b | `740185b21d22ceb83a11c3aa62ad5842ef32c70f6096d756bbee85a1e4ec34b8` | Intel(R) Xeon(R) 6975P-C | 1.0166 |
