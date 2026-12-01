# Arena leaderboard

Tie on this suite between **gemma4-e2b, gemma4-e4b, ornith-1-5-9b, phi4-mini, qwen25-coder-7b, qwen35-4b, qwen35-9b** (5/5 tasks, 32/32 tests). Generation time does not break a quality tie.

Quality is hidden unit tests only. A model vote is not used here.

- run: `46747707885`
- wave: `all`
- suite name: `python`
- sha: `a3bb69cb6fa7d12ebae903f084dfb64ae61cf4d4`
- suite: `0656b7321a81`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | gemma4-e2b | 5/5 | 32/32 | 89.3 | 17.0 | 123.9 | 4.15 GiB |
| 1 | gemma4-e4b | 5/5 | 32/32 | 142.4 | 6.7 | 85.5 | 7.51 GiB |
| 1 | ornith-1-5-9b | 5/5 | 32/32 | 157.4 | 4.1 | 17.8 | 8.59 GiB |
| 1 | phi4-mini | 5/5 | 32/32 | 56.1 | 7.6 | 88.9 | 5.02 GiB |
| 1 | qwen25-coder-7b | 5/5 | 32/32 | 116.0 | 5.1 | 22.9 | 7.51 GiB |
| 1 | qwen35-4b | 5/5 | 32/32 | 71.6 | 10.9 | 38.4 | 4.28 GiB |
| 1 | qwen35-9b | 5/5 | 32/32 | 128.8 | 5.5 | 20.6 | 8.38 GiB |
| 8 | granite-4-2-8b | 4/5 | 26/32 | 183.8 | 5.6 | 11.6 | 8.96 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| gemma4-e2b | n/a | n/a | 295.3 |
| gemma4-e4b | n/a | n/a | 528.6 |
| ornith-1-5-9b | n/a | n/a | 540.6 |
| phi4-mini | n/a | n/a | 198.1 |
| qwen25-coder-7b | n/a | n/a | 389.4 |
| qwen35-4b | n/a | n/a | 239.8 |
| qwen35-9b | n/a | n/a | 430.0 |
| granite-4-2-8b | n/a | n/a | 612.6 |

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

Protocol `arena-v1`. Wall seconds and the t/s columns were recovered from the run's `time.txt` and the llama.cpp footer. Token counts were not recorded on this run.
