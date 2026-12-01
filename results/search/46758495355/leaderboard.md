# Arena leaderboard

**yi-coder-9b** is the winner on this suite (1/4 tasks, 11/16 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46758495355`
- wave: `search`
- suite name: `rust`
- sha: `fe08366504bbbad3fcd0caacd36668783be45ea3`
- suite: `b1c6c62bcb4c`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | yi-coder-9b | 1/4 | 11/16 | 206.5 | 4.0 | 36.8 | 10.17 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| yi-coder-9b | 798 | 716 | 791.8 |

## Per task

| model | accept_if_current | fnv1a64_hex | quote_brackets | retry_delay_ms |
| --- | ---: | ---: | ---: | ---: |
| yi-coder-9b | pass | 1/5 | compile | 5/6 |
