# Arena leaderboard

**qwen35-9b** is the winner on this suite (1/3 tasks, 11/11 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46767375686`
- wave: `probe`
- suite name: `rung2`
- sha: `09c4ec5eed77e0efed55dcd497711bb89ad660b3`
- suite: `0bc1cdc7c6eb`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | qwen35-9b | 1/3 | 11/11 | 327.4 | 4.5 | 12.7 | 8.41 GiB |
| 2 | ornith-1-5-9b | 0/3 | 7/10 | 228.3 | 5.3 | 13.2 | 8.62 GiB |
| 3 | yi-coder-9b | 0/3 | 0/0 | 184.3 | 6.6 | 34.1 | 9.02 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| qwen35-9b | 968 | 1061 | 1202.3 |
| ornith-1-5-9b | 968 | 734 | 821.7 |
| yi-coder-9b | 1009 | 930 | 671.1 |

## Per task

| model | apply_ledger | clip_spans | grid_walk |
| --- | ---: | ---: | ---: |
| qwen35-9b | pass | compile | compile |
| ornith-1-5-9b | compile | compile | 7/10 |
| yi-coder-9b | compile | compile | compile |
