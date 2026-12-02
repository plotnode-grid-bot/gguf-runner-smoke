# Arena leaderboard

**granite-3b-code** is the winner on this suite (1/4 tasks, 5/5 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46794433349`
- wave: `search`
- suite name: `rust`
- sha: `06d5902368df1c363247d0c2ebce90dfe9260109`
- suite: `b1c6c62bcb4c`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | granite-3b-code | 1/4 | 5/5 | 73.8 | 12.0 | 28.4 | 4.18 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| granite-3b-code | 786 | 410 | 249.5 |

## Per task

| model | accept_if_current | fnv1a64_hex | quote_brackets | retry_delay_ms |
| --- | ---: | ---: | ---: | ---: |
| granite-3b-code | pass | compile | compile | compile |
