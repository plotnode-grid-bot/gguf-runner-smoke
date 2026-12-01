# Arena leaderboard

**qwen35-9b** is the winner on this suite (1/3 tasks, 11/11 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46767375686+46770428246`
- wave: `all`
- suite name: `rung2`
- sha: `a11ad63bf04e257eb9f4d12c5502dff08800eeaf`
- suite: `0bc1cdc7c6eb`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | qwen35-9b | 1/3 | 11/11 | 327.4 | 4.5 | 12.7 | 8.41 GiB |
| 2 | gemma4-e4b | 0/3 | 10/11 | 223.2 | 6.9 | 110.0 | 7.55 GiB |
| 3 | ornith-1-5-9b | 0/3 | 7/10 | 228.3 | 5.3 | 13.2 | 8.62 GiB |
| 4 | deepseek-coder-6.7b | 0/3 | 0/0 | 374.4 | 4.5 | 50.7 | 8.63 GiB |
| 4 | gemma4-e2b | 0/3 | 0/0 | 94.5 | 18.7 | 205.9 | 4.17 GiB |
| 4 | granite-4-2-8b | 0/3 | 0/0 | 277.5 | 6.5 | 34.4 | 8.99 GiB |
| 4 | qwen35-4b | 0/3 | 0/0 | 163.4 | 9.8 | 25.4 | 4.30 GiB |
| 4 | yi-coder-9b | 0/3 | 0/0 | 184.3 | 6.6 | 34.1 | 9.02 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| qwen35-9b | 968 | 1061 | 1202.3 |
| gemma4-e4b | 965 | 1435 | 861.0 |
| ornith-1-5-9b | 968 | 734 | 821.7 |
| deepseek-coder-6.7b | 1123 | 1536 | 1453.1 |
| gemma4-e2b | 965 | 1536 | 344.1 |
| granite-4-2-8b | 977 | 1536 | 1026.5 |
| qwen35-4b | 968 | 1136 | 607.0 |
| yi-coder-9b | 1009 | 930 | 671.1 |

## Per task

| model | apply_ledger | clip_spans | grid_walk |
| --- | ---: | ---: | ---: |
| qwen35-9b | pass | compile | compile |
| gemma4-e4b | 10/11 | compile | compile |
| ornith-1-5-9b | compile | compile | 7/10 |
| deepseek-coder-6.7b | compile | compile | compile |
| gemma4-e2b | compile | compile | compile |
| granite-4-2-8b | compile | compile | compile |
| qwen35-4b | compile | compile | compile |
| yi-coder-9b | compile | compile | compile |
