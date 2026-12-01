# Arena leaderboard

**deepseek-coder-6.7b** is the winner on this suite (2/4 tasks, 14/16 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46759666207`
- wave: `search`
- suite name: `rust`
- sha: `14218c774a3138d4fa380406ef81b95cceb3072a`
- suite: `b1c6c62bcb4c`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | deepseek-coder-6.7b | 2/4 | 14/16 | 418.2 | 6.2 | 14.5 | 7.78 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| deepseek-coder-6.7b | 943 | 2048 | 1540.5 |

## Per task

| model | accept_if_current | fnv1a64_hex | quote_brackets | retry_delay_ms |
| --- | ---: | ---: | ---: | ---: |
| deepseek-coder-6.7b | pass | compile | 3/5 | pass |
