# Arena leaderboard

**codegemma-7b** is the winner on this suite (1/4 tasks, 10/15 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46761347801`
- wave: `search`
- suite name: `rust`
- sha: `2d4e11f4b8d79f30e446a2cc06fc87234260d525`
- suite: `b1c6c62bcb4c`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | codegemma-7b | 1/4 | 10/15 | 188.7 | 5.0 | 20.1 | 9.41 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| codegemma-7b | 791 | 629 | 656.5 |

## Per task

| model | accept_if_current | fnv1a64_hex | quote_brackets | retry_delay_ms |
| --- | ---: | ---: | ---: | ---: |
| codegemma-7b | pass | 1/5 | 4/5 | compile |
