# Arena leaderboard

> Not a split. Prep masked the token, GitHub dropped that job output, and both RPC ports refused the connection (`Failed to connect to 127.0.0.1:17000` and `:17001`). llama.cpp loaded Qwen2.5-Coder-14B Q4 on the primary alone. Peak RSS 14.67 GiB on a 16 GB runner. Kept so the miss stays in the paper. Do not compare it to the rung2 board as a multi-runner result.

**qwen25-coder-14b** is the winner on this suite (0/3 tasks, 0/0 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46771512928`
- wave: `split`
- suite name: `rung2`
- sha: `a11ad63bf04e257eb9f4d12c5502dff08800eeaf`
- suite: `0bc1cdc7c6eb`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | qwen25-coder-14b | 0/3 | 0/0 | 386.4 | 3.3 | 11.6 | 14.67 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| qwen25-coder-14b | 938 | 857 | 1326.3 |

## Per task

| model | apply_ledger | clip_spans | grid_walk |
| --- | ---: | ---: | ---: |
| qwen25-coder-14b | compile | compile | compile |
