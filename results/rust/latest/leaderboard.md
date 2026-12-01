# Arena leaderboard

**qwen35-9b** is the winner on this suite (4/4 tasks, 21/21 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46758495355`
- wave: `search`
- suite name: `rust`
- sha: `fe08366504bbbad3fcd0caacd36668783be45ea3`
- suite: `b1c6c62bcb4c`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | qwen35-9b | 4/4 | 21/21 | 190.4 | 5.2 | 12.4 | 8.38 GiB |
| 2 | ornith-1-5-9b | 3/4 | 20/21 | 144.0 | 6.0 | 20.6 | 8.60 GiB |
| 3 | qwen35-4b | 3/4 | 17/21 | 102.0 | 6.7 | 64.3 | 5.76 GiB |
| 4 | gemma4-e4b | 3/4 | 16/16 | 152.2 | 8.4 | 34.3 | 7.02 GiB |
| 5 | granite-4-2-8b | 2/4 | 12/16 | 352.8 | 4.2 | 18.5 | 8.96 GiB |
| 6 | gemma4-e2b | 2/4 | 10/10 | 103.9 | 13.1 | 331.0 | 4.38 GiB |
| 7 | yi-coder-9b | 1/4 | 11/16 | 206.5 | 4.0 | 36.8 | 10.17 GiB |
| 8 | phi4-mini | 1/4 | 6/15 | 60.5 | 12.8 | 51.9 | 3.88 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| qwen35-9b | n/a | n/a | 664.2 |
| ornith-1-5-9b | n/a | n/a | 498.2 |
| qwen35-4b | n/a | n/a | 384.2 |
| gemma4-e4b | n/a | n/a | 526.8 |
| granite-4-2-8b | n/a | n/a | 1321.8 |
| gemma4-e2b | n/a | n/a | 391.8 |
| yi-coder-9b | 798 | 716 | 791.8 |
| phi4-mini | n/a | n/a | 204.7 |

## Per task

| model | accept_if_current | fnv1a64_hex | quote_brackets | retry_delay_ms |
| --- | ---: | ---: | ---: | ---: |
| qwen35-9b | pass | pass | pass | pass |
| ornith-1-5-9b | pass | pass | 4/5 | pass |
| qwen35-4b | pass | pass | 1/5 | pass |
| gemma4-e4b | pass | pass | compile | pass |
| granite-4-2-8b | pass | 1/5 | compile | pass |
| gemma4-e2b | pass | pass | compile | compile |
| yi-coder-9b | pass | 1/5 | compile | 5/6 |
| phi4-mini | pass | 0/5 | 1/5 | compile |

Spliced by search run `46758495355`: `yi-coder-9b` replaced `qwen25-coder-7b`. The other rows are from run `46754489835` and were not re-run.
