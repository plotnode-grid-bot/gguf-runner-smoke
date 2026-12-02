# Arena leaderboard

**qwen35-9b** is the winner on this suite (2/3 tasks, 21/21 tests).

Quality is hidden unit tests only. A model vote is not used here.

This is a harness protocol. It is not the rust, rung2, or split board. Do not merge those ranks.
A cell written as `before → after` was compiled once, then repaired once. The rank uses the second reply.

- run: `46803313663`
- wave: `probe`
- suite name: `harness-v1`
- sha: `cef3d8563fe084cf7b1e90323e25962cfa3df0b3`
- suite: `91a12bb774d6`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | qwen35-9b | 2/3 | 21/21 | 479.6 | 5.6 | 22.9 | 8.49 GiB |
| 2 | ornith-1-5-9b | 1/3 | 26/30 | 385.9 | 5.6 | 13.4 | 8.71 GiB |
| 3 | granite-4-2-8b | 1/3 | 9/9 | 784.1 | 5.0 | 19.3 | 9.02 GiB |
| 4 | qwen3-8b | 0/3 | 18/21 | 357.1 | 5.6 | 13.3 | 8.25 GiB |
| 5 | gemma4-e4b | 0/3 | 9/10 | 445.3 | 7.9 | 36.1 | 7.12 GiB |
| 6 | deepseek-coder-6.7b | 0/3 | 0/0 | 1002.3 | 4.1 | 18.6 | 7.82 GiB |
| 6 | gemma4-e2b | 0/3 | 0/0 | 207.3 | 18.1 | 208.0 | 4.20 GiB |
| 6 | qwen35-4b | 0/3 | 0/0 | 437.4 | 6.1 | 71.0 | 5.85 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| qwen35-9b | 3357 | 1744 | 1784.6 |
| ornith-1-5-9b | 2251 | 1094 | 1405.9 |
| granite-4-2-8b | 4615 | 2580 | 2927.2 |
| qwen3-8b | 2060 | 1004 | 1295.7 |
| gemma4-e4b | 3516 | 2547 | 1632.2 |
| deepseek-coder-6.7b | 4772 | 2975 | 3838.2 |
| gemma4-e2b | 4486 | 3072 | 761.9 |
| qwen35-4b | 4377 | 2233 | 1695.1 |

## Per task

| model | apply_ledger | clip_spans | grid_walk |
| --- | ---: | ---: | ---: |
| qwen35-9b | compile → pass | compile → compile | pass |
| ornith-1-5-9b | compile → 10/11 | pass | 7/10 |
| granite-4-2-8b | compile → compile | compile → pass | compile → compile |
| qwen3-8b | 9/11 | compile → compile | 9/10 |
| gemma4-e4b | compile → compile | compile → compile | 9/10 |
| deepseek-coder-6.7b | compile → no-code | compile → compile | compile → compile |
| gemma4-e2b | compile → compile | compile → compile | compile → compile |
| qwen35-4b | compile → compile | compile → compile | compile → compile |
