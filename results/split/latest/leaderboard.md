# Arena leaderboard

> Transport failure, not a model score. RPC did connect (`-ngl 99`, no "Failed to connect"). Each task then died while uploading one ~35MB tensor (`send failed` around 22MB of 35MB, `Remote RPC server crashed or returned malformed response`). The worker process was still alive at the end. No tokens were generated. Do not read 0/3 as the 14B failing the rung.

**qwen25-coder-14b** is the winner on this suite (0/3 tasks, 0/0 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46775653304`
- wave: `split`
- suite name: `rung2`
- sha: `fd322555c746cd38343c6f7f1567c398ce7c84ec`
- suite: `0bc1cdc7c6eb`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | qwen25-coder-14b | 0/3 | 0/0 | 107.6 | n/a | n/a | 8.46 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| qwen25-coder-14b | n/a | n/a | 1.2 |

## Per task

| model | apply_ledger | clip_spans | grid_walk |
| --- | ---: | ---: | ---: |
| qwen25-coder-14b | no-code | no-code | no-code |
