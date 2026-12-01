# Arena leaderboard

Tie on this suite between **gemma4-e2b, gemma4-e4b, ornith-1-5-9b, phi4-mini, qwen25-coder-7b, qwen35-4b, qwen35-9b** (5/5 tasks, 32/32 tests). Generation time does not break a quality tie.

Quality is hidden unit tests only. A model vote is not used here.

- run: `46747707885`
- wave: `all`
- sha: `a3bb69cb6fa7d12ebae903f084dfb64ae61cf4d4`
- suite: `0656b7321a81`

| rank | model | tasks | tests | gen sec | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | gemma4-e2b | 5/5 | 32/32 | n/a | 4.15 GiB |
| 1 | gemma4-e4b | 5/5 | 32/32 | n/a | 7.51 GiB |
| 1 | ornith-1-5-9b | 5/5 | 32/32 | n/a | 8.59 GiB |
| 1 | phi4-mini | 5/5 | 32/32 | n/a | 5.02 GiB |
| 1 | qwen25-coder-7b | 5/5 | 32/32 | n/a | 7.51 GiB |
| 1 | qwen35-4b | 5/5 | 32/32 | n/a | 4.28 GiB |
| 1 | qwen35-9b | 5/5 | 32/32 | n/a | 8.38 GiB |
| 8 | granite-4-2-8b | 4/5 | 26/32 | n/a | 8.96 GiB |

## Per task

| model | bracket_ok | clamp_span | parse_kv | retry_delay | stable_dedupe |
| --- | ---: | ---: | ---: | ---: | ---: |
| gemma4-e2b | pass | pass | pass | pass | pass |
| gemma4-e4b | pass | pass | pass | pass | pass |
| ornith-1-5-9b | pass | pass | pass | pass | pass |
| phi4-mini | pass | pass | pass | pass | pass |
| qwen25-coder-7b | pass | pass | pass | pass | pass |
| qwen35-4b | pass | pass | pass | pass | pass |
| qwen35-9b | pass | pass | pass | pass | pass |
| granite-4-2-8b | pass | pass | pass | pass | 0/6 |
