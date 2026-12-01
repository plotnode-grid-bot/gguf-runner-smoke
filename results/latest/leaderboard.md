# Arena leaderboard

Tie on this suite between **gemma4-e2b, phi4-mini, qwen35-4b** (5/5 tasks, 32/32 tests). Generation time does not break a quality tie.

Quality is hidden unit tests only. A model vote is not used here.

- run: `46746175465`
- wave: `light`
- sha: `2811aca2df83a33297eea39b808619481c952cf3`
- suite: `0656b7321a81`

| rank | model | tasks | tests | gen sec | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | gemma4-e2b | 5/5 | 32/32 | n/a | 4.15 GiB |
| 1 | phi4-mini | 5/5 | 32/32 | n/a | 3.87 GiB |
| 1 | qwen35-4b | 5/5 | 32/32 | n/a | 4.28 GiB |

## Per task

| model | bracket_ok | clamp_span | parse_kv | retry_delay | stable_dedupe |
| --- | ---: | ---: | ---: | ---: | ---: |
| gemma4-e2b | pass | pass | pass | pass | pass |
| phi4-mini | pass | pass | pass | pass | pass |
| qwen35-4b | pass | pass | pass | pass | pass |
