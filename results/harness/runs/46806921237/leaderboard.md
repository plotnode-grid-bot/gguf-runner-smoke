# Arena leaderboard

**qwen35-9b** is the winner on this suite (3/3 tasks, 30/30 tests).

Quality is hidden unit tests only. A model vote is not used here.

This is a harness protocol. It is not the rust, rung2, or split board. Do not merge those ranks.
A cell written as `before → after` was compiled once, then repaired once. The rank uses the second reply.

- run: `46806921237`
- wave: `probe`
- suite name: `harness-v2`
- sha: `47b5cc448128f03b1dd97e627cc91398cf8f00ed`
- suite: `cb000deb98bc`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | qwen35-9b | 3/3 | 30/30 | 500.7 | 5.7 | 22.9 | 8.49 GiB |
| 2 | gemma4-e4b | 2/3 | 29/30 | 231.1 | 8.3 | 36.7 | 7.07 GiB |
| 3 | ornith-1-5-9b | 2/3 | 19/19 | 550.3 | 6.1 | 22.2 | 8.71 GiB |
| 4 | qwen3-8b | 1/3 | 27/30 | 231.3 | 6.0 | 22.6 | 8.24 GiB |
| 5 | qwen35-4b | 1/3 | 20/21 | 134.9 | 12.6 | 71.3 | 4.38 GiB |
| 6 | gemma4-e2b | 0/3 | 9/10 | 132.5 | 22.9 | 383.2 | 4.20 GiB |
| 7 | deepseek-coder-6.7b | 0/3 | 4/11 | 476.8 | 6.9 | 44.0 | 7.82 GiB |
| 8 | granite-4-2-8b | 0/3 | 0/0 | 773.3 | 3.7 | 40.5 | 9.99 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| qwen35-9b | 3499 | 1864 | 1868.3 |
| gemma4-e4b | 1390 | 1494 | 846.0 |
| ornith-1-5-9b | 4140 | 2047 | 2036.8 |
| qwen3-8b | 1354 | 935 | 848.7 |
| qwen35-4b | 2330 | 1170 | 498.1 |
| gemma4-e2b | 3546 | 2551 | 479.2 |
| deepseek-coder-6.7b | 3816 | 2560 | 1781.8 |
| granite-4-2-8b | 4574 | 2413 | 3001.1 |

## Per task

| model | apply_ledger | clip_spans | grid_walk |
| --- | ---: | ---: | ---: |
| qwen35-9b | compile → pass | pass | compile → pass |
| gemma4-e4b | pass | pass | 9/10 |
| ornith-1-5-9b | compile → compile | compile → pass | compile → pass |
| qwen3-8b | 9/11 | pass | 9/10 |
| qwen35-4b | pass | compile → compile | 9/10 |
| gemma4-e2b | compile → compile | compile → compile | 9/10 |
| deepseek-coder-6.7b | 4/11 | compile → compile | compile → compile |
| granite-4-2-8b | compile → compile | compile → compile | compile → compile |
