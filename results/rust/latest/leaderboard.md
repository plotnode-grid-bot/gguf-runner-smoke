# Arena leaderboard

**qwen35-9b** is the winner on this suite (4/4 tasks, 21/21 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46791321701`
- wave: `search`
- suite name: `rust`
- sha: `cd14b8fb24b8b6810e6ceee4f8044e5c998e589d`
- suite: `b1c6c62bcb4c`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | qwen35-9b | 4/4 | 21/21 | 190.4 | 5.2 | 12.4 | 8.38 GiB |
| 2 | ornith-1-5-9b | 3/4 | 20/21 | 144.0 | 6.0 | 20.6 | 8.60 GiB |
| 3 | qwen35-4b | 3/4 | 17/21 | 102.0 | 6.7 | 64.3 | 5.76 GiB |
| 4 | gemma4-e4b | 3/4 | 16/16 | 152.2 | 8.4 | 34.3 | 7.02 GiB |
| 5 | qwen3-8b | 2/4 | 15/16 | 157.2 | 4.4 | 48.1 | 9.21 GiB |
| 6 | deepseek-coder-6.7b | 2/4 | 14/16 | 418.2 | 6.2 | 14.5 | 7.78 GiB |
| 7 | granite-4-2-8b | 2/4 | 12/16 | 352.8 | 4.2 | 18.5 | 8.96 GiB |
| 8 | gemma4-e2b | 2/4 | 10/10 | 103.9 | 13.1 | 331.0 | 4.38 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| qwen35-9b | n/a | n/a | 664.2 |
| ornith-1-5-9b | n/a | n/a | 498.2 |
| qwen35-4b | n/a | n/a | 384.2 |
| gemma4-e4b | n/a | n/a | 526.8 |
| qwen3-8b | 742 | 585 | 597.0 |
| deepseek-coder-6.7b | 943 | 2048 | 1540.5 |
| granite-4-2-8b | n/a | n/a | 1321.8 |
| gemma4-e2b | n/a | n/a | 391.8 |

## Per task

| model | accept_if_current | fnv1a64_hex | quote_brackets | retry_delay_ms |
| --- | ---: | ---: | ---: | ---: |
| qwen35-9b | pass | pass | pass | pass |
| ornith-1-5-9b | pass | pass | 4/5 | pass |
| qwen35-4b | pass | pass | 1/5 | pass |
| gemma4-e4b | pass | pass | compile | pass |
| qwen3-8b | 4/5 | compile | pass | pass |
| deepseek-coder-6.7b | pass | compile | 3/5 | pass |
| granite-4-2-8b | pass | 1/5 | compile | pass |
| gemma4-e2b | pass | pass | compile | compile |

Spliced by search run `46791321701`: `qwen3-8b` replaced `yi-coder-9b`. The other rows are from run `46759666207` and were not re-run.
