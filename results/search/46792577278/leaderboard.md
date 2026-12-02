# Arena leaderboard

**starcoder2-7b** is the winner on this suite (0/4 tasks, 0/0 tests).

Quality is hidden unit tests only. A model vote is not used here.

- run: `46792577278`
- wave: `search`
- suite name: `rust`
- sha: `ec33bbd917d31b12e62b2539d5df1b4d9c6091d7`
- suite: `b1c6c62bcb4c`

| rank | model | tasks | tests | wall sec | gen t/s | prompt t/s | peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | starcoder2-7b | 0/4 | 0/0 | 409.0 | 6.3 | 13.7 | 7.34 GiB |

Wall seconds add a cold model load on every task. gen t/s is decode speed and does not include that load. When `--perf` recorded token counts, gen t/s is tokens divided by eval time. Otherwise it is the mean of the per-task footer rates. Neither number changes the rank.

| model | prompt tok | gen tok | user sec |
| --- | ---: | ---: | ---: |
| starcoder2-7b | 886 | 2048 | 1511.5 |

## Per task

| model | accept_if_current | fnv1a64_hex | quote_brackets | retry_delay_ms |
| --- | ---: | ---: | ---: | ---: |
| starcoder2-7b | no-code | no-code | no-code | no-code |
