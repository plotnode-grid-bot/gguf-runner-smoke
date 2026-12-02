# Arena leaderboard

**yi-coder-9b** is the winner on this suite (2/3 tasks, 27/30 tests).

Quality is hidden unit tests only. A model vote is not used here.

This is a harness protocol. It is not the rust, rung2, or split board. Do not merge those ranks.
A cell written as `before → after` was compiled once, then repaired once. The rank uses the second reply.

- run: `46795473940`
- wave: `probe`
- suite name: `harness-v2`
- sha: `94255bed1622cb2e27bd60b18b4ab627d75fd166`
- suite: `cb000deb98bc`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | yi-coder-9b | 2/3 | 27/30 | 627.2 | 4.7 | 11.1 | 9.05 GiB |
| 2 | qwen35-9b | 2/3 | 21/21 | 545.0 | 3.6 | 39.4 | 10.90 GiB |
| 3 | ornith-1-5-9b | 2/3 | 19/19 | 575.1 | 5.7 | 22.1 | 8.71 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| yi-coder-9b | 2705 | 1687 | 2319.2 |
| qwen35-9b | 3577 | 1610 | 2101.0 |
| ornith-1-5-9b | 4140 | 2047 | 2127.9 |

## Per task

| model | apply_ledger | clip_spans | grid_walk |
| --- | ---: | ---: | ---: |
| yi-coder-9b | 8/11 | compile → pass | pass |
| qwen35-9b | pass | compile → compile | compile → pass |
| ornith-1-5-9b | compile → compile | compile → pass | compile → pass |
