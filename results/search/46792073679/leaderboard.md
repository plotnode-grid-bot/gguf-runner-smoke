# Arena leaderboard

**qwen25-coder-3b** is the winner on this suite (0/4 tasks, 0/0 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46792073679`
- wave: `search`
- suite name: `rust`
- sha: `7d02e6323d8c59289eba3af554b041df37757fa0`
- suite: `b1c6c62bcb4c`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | qwen25-coder-3b | 0/4 | 0/0 | 54.6 | 10.6 | 115.1 | 3.88 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| qwen25-coder-3b | 726 | 463 | 205.3 |

## Per task

| model | accept_if_current | fnv1a64_hex | quote_brackets | retry_delay_ms |
| --- | ---: | ---: | ---: | ---: |
| qwen25-coder-3b | compile | compile | compile | compile |
