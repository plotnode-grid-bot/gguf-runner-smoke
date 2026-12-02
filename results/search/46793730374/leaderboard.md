# Arena leaderboard

**granite-8b-code** is the winner on this suite (1/4 tasks, 5/5 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46793730374`
- wave: `search`
- suite name: `rust`
- sha: `7cd7ed246cbcba53415a3456f1a754bd615b3f51`
- suite: `b1c6c62bcb4c`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | granite-8b-code | 1/4 | 5/5 | 141.9 | 6.2 | 20.0 | 8.45 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| granite-8b-code | 786 | 512 | 486.2 |

## Per task

| model | accept_if_current | fnv1a64_hex | quote_brackets | retry_delay_ms |
| --- | ---: | ---: | ---: | ---: |
| granite-8b-code | pass | compile | compile | compile |
