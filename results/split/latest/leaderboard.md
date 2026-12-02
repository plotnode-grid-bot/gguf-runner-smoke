# Arena leaderboard

**qwen25-coder-14b** is the winner on this suite (0/3 tasks, 0/0 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46786229020`
- wave: `split`
- suite name: `rung2`
- sha: `5401425ae29790db0beca0feebf620309f6747e3`
- suite: `0bc1cdc7c6eb`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | qwen25-coder-14b | 0/3 | 0/0 | 690.4 | 2.2 | 22.2 | 8.46 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| qwen25-coder-14b | 938 | 802 | 2.2 |

## Per task

| model | apply_ledger | clip_spans | grid_walk |
| --- | ---: | ---: | ---: |
| qwen25-coder-14b | compile | compile | compile |
