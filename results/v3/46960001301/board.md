# v3 board, run 46960001301

- sha: `8aae9939257c5dbc5d7d1d2747a4d79951276edc`
- suite hash: `d600806e668dcfe3ab1c1698d7b5b2befdede83447f566bf79b6a9ca8cd5fef3` (matches catalog.json)
- evaluator hash: `180c1e801cf474e1f951bf5dc7028f29375e2e5d5bb469a09fcd5f872171dfe4`
- hidden seed: `7603174634601102531`
- llama.cpp: b12904-b7a59f3f5
- 42 tasks x 4 samples. Sample s0 is temperature 0; the rest are temperature 0.7.

Rates show the share, the count, and the Wilson 95% interval in brackets.

## Ranking

pass@4, then pass@1, then mean pass rate; neighbours compared with exact McNemar on per-task pass@4, alpha 0.05.

| # | model | configuration | pass@4 | pass@1 (temp 0) | mean pass rate | vs next |
| --- | --- | --- | --- | --- | --- | --- |
| | no complete model | | | | | |

## pass@k

| model | pass@1 | pass@2 | pass@3 | pass@4 |
| --- | --- | --- | --- | --- |

## Cost and stops

| model | solved tasks | solved per generation hour | generated tokens per solved task | generated tokens per second | hit token cap | statuses |
| --- | --- | --- | --- | --- | --- | --- |

## Incomplete models (not ranked)

- **lfm25-24b-a2b** (compile_error 56, extraction_failed 9, infra 22, pass 37, truncated 9, wrong_answer 35)
  - infra lfm25-24b-a2b/tokenize/s1: generation failed (stop_reason error)
  - infra lfm25-24b-a2b/tokenize/s2: generation failed (stop_reason error)
  - infra lfm25-24b-a2b/tokenize/s3: generation failed (stop_reason error)
  - infra lfm25-24b-a2b/top_k_stable/s1: generation failed (stop_reason error)
  - infra lfm25-24b-a2b/top_k_stable/s2: generation failed (stop_reason error)
  - infra lfm25-24b-a2b/top_k_stable/s3: generation failed (stop_reason error)
  - infra lfm25-24b-a2b/undo_redo/s0: generation failed (stop_reason error)
  - infra lfm25-24b-a2b/undo_redo/s1: generation failed (stop_reason error)

## Models

| model | gguf sha256 | architecture | CPU | generation hours |
| --- | --- | --- | --- | --- |
| lfm25-24b-a2b | `d54834c785c7e265f1cb7375e47aa6f55a0b7cfab75816254c4d2e0c82fd5efc` | aarch64 | n/a | 4.7626 |
