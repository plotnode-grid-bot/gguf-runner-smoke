# Arena leaderboard

**qwen25-coder-14b** is the winner on this suite (0/3 tasks, 0/0 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46777117155`
- wave: `split`
- suite name: `rung2`
- sha: `d54493c38a9b0b823cd640440f38a391872bd0f0`
- suite: `0bc1cdc7c6eb`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | qwen25-coder-14b | 0/3 | 0/0 | 105.7 | n/a | n/a | 8.46 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| qwen25-coder-14b | n/a | n/a | 0.9 |

## Per task

| model | apply_ledger | clip_spans | grid_walk |
| --- | ---: | ---: | ---: |
| qwen25-coder-14b | no-code | no-code | no-code |
