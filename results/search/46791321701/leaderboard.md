# Arena leaderboard

**qwen3-8b** is the winner on this suite (2/4 tasks, 15/16 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46791321701`
- wave: `search`
- suite name: `rust`
- sha: `cd14b8fb24b8b6810e6ceee4f8044e5c998e589d`
- suite: `b1c6c62bcb4c`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | qwen3-8b | 2/4 | 15/16 | 157.2 | 4.4 | 48.1 | 9.21 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| qwen3-8b | 742 | 585 | 597.0 |

## Per task

| model | accept_if_current | fnv1a64_hex | quote_brackets | retry_delay_ms |
| --- | ---: | ---: | ---: | ---: |
| qwen3-8b | 4/5 | compile | pass | pass |
