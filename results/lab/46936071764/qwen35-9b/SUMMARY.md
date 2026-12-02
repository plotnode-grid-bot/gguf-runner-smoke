### server on qwen35-9b (x86_64, 4 cpus, 15.6 GiB)

| mode | total wall s | peak VmHWM GiB | notes |
|---|---|---|---|
| cold llama-cli x6 | 182.21 | 8.41 | model loaded every time |
| one llama-server | 135.81 | 8.64 | load 3.5 s, wall incl. load 139.3 s |

| # | prompt | cold prompt tokens | server prompt tokens | server cache_n | server gen tok/s | stop_type | server wall s |
|---|---|---|---|---|---|---|---|
| 1 | apply_ledger.txt | 322 | 322 | 0 | 6.75 | limit | 26.9 |
| 2 | clip_spans.txt | 323 | 323 | 0 | 6.86 | limit | 26.4 |
| 3 | grid_walk.txt | 323 | 323 | 0 | 6.92 | limit | 26.2 |
| 4 | apply_ledger.txt | 322 | 4 | 318 | 6.85 | limit | 18.9 |
| 5 | clip_spans.txt | 323 | 4 | 319 | 6.84 | limit | 18.9 |
| 6 | grid_walk.txt | 323 | 4 | 319 | 6.92 | limit | 18.6 |
