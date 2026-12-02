# Arena leaderboard

Tie on this suite between **ornith-1-5-9b, yi-coder-9b** (2/3 tasks, 27/30 tests). Generation time does not break a quality tie.

Quality is hidden unit tests only. A model vote is not used here.

This is a harness protocol. It is not the rust, rung2, or split board. Do not merge those ranks.
A cell written as `before → after` was compiled once, then repaired once. The rank uses the second reply.

- run: `46794173821`
- wave: `probe`
- suite name: `harness-v1`
- sha: `245e3275ff774a27613d9211df0cb516d256c49b`
- suite: `91a12bb774d6`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | ornith-1-5-9b | 2/3 | 27/30 | 399.0 | 3.6 | 35.0 | 10.29 GiB |
| 1 | yi-coder-9b | 2/3 | 27/30 | 305.4 | 3.5 | 32.0 | 10.21 GiB |
| 3 | qwen35-9b | 2/3 | 21/21 | 390.4 | 3.8 | 41.1 | 10.90 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| ornith-1-5-9b | 2334 | 1166 | 1531.9 |
| yi-coder-9b | 1348 | 905 | 1175.8 |
| qwen35-9b | 2286 | 1234 | 1506.2 |

## Per task

| model | apply_ledger | clip_spans | grid_walk |
| --- | ---: | ---: | ---: |
| ornith-1-5-9b | compile → pass | pass | 7/10 |
| yi-coder-9b | 8/11 | pass | pass |
| qwen35-9b | pass | compile → compile | pass |
