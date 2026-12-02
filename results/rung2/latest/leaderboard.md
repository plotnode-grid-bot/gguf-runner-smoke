# Arena leaderboard

**qwen35-9b** is the winner on this suite (1/3 tasks, 11/11 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46803321669`
- wave: `all`
- suite name: `rung2`
- sha: `cef3d8563fe084cf7b1e90323e25962cfa3df0b3`
- suite: `0bc1cdc7c6eb`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | qwen35-9b | 1/3 | 11/11 | 315.6 | 3.5 | 37.8 | 10.90 GiB |
| 2 | gemma4-e4b | 0/3 | 10/11 | 208.1 | 8.5 | 35.6 | 7.05 GiB |
| 3 | qwen3-8b | 0/3 | 9/11 | 232.9 | 5.7 | 13.3 | 8.21 GiB |
| 4 | ornith-1-5-9b | 0/3 | 7/10 | 226.7 | 5.4 | 13.1 | 8.62 GiB |
| 5 | deepseek-coder-6.7b | 0/3 | 0/0 | 352.7 | 5.9 | 14.7 | 7.80 GiB |
| 5 | gemma4-e2b | 0/3 | 0/0 | 109.9 | 16.6 | 125.2 | 4.17 GiB |
| 5 | granite-4-2-8b | 0/3 | 0/0 | 272.0 | 6.6 | 35.8 | 8.98 GiB |
| 5 | qwen35-4b | 0/3 | 0/0 | 165.6 | 9.8 | 24.2 | 4.30 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| qwen35-9b | 968 | 997 | 1213.5 |
| gemma4-e4b | 965 | 1415 | 755.3 |
| qwen3-8b | 950 | 822 | 839.5 |
| ornith-1-5-9b | 968 | 734 | 812.7 |
| deepseek-coder-6.7b | 1123 | 1536 | 1302.6 |
| gemma4-e2b | 965 | 1536 | 398.3 |
| granite-4-2-8b | 977 | 1536 | 1007.8 |
| qwen35-4b | 968 | 1136 | 615.4 |

## Per task

| model | apply_ledger | clip_spans | grid_walk |
| --- | ---: | ---: | ---: |
| qwen35-9b | pass | compile | compile |
| gemma4-e4b | 10/11 | compile | compile |
| qwen3-8b | 9/11 | compile | compile |
| ornith-1-5-9b | compile | compile | 7/10 |
| deepseek-coder-6.7b | compile | compile | compile |
| gemma4-e2b | compile | compile | compile |
| granite-4-2-8b | compile | compile | compile |
| qwen35-4b | compile | compile | compile |
