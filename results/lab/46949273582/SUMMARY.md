## hf-bartowski-cerebras-qwen3-coder-reap-25b-a3b-gguf-cerebras-qw

### bigmodel on hf-bartowski-cerebras-qwen3-coder-reap-25b-a3b-gguf-cerebras-qw (x86_64, 4 cpus, 15.6 GiB)

loaded: yes, any OOM: no

| arm | status | VmHWM GiB | RssAnon GiB | RssFile GiB | RssShmem GiB | time -v GiB | n_ctx | pp / tg tok/s |
|---|---|---|---|---|---|---|---|---|
| default | ok | 11.66 | 0.31 | 11.36 | 0.00 | 11.66 | 2048 | 81.0 / 12.97 |
| load_mode_none | ok | 11.18 | 11.15 | 0.03 | 0.00 | 11.18 | 2048 | 37.0 / 11.80 |
| load_mode_mmap | ok | 11.66 | 0.31 | 11.36 | 0.00 | 11.66 | 2048 | 80.0 / 13.69 |
| load_mode_mlock | ok | 11.65 | 11.63 | 0.03 | 0.00 | 11.65 | 2048 | 81.2 / 13.02 |
| load_mode_mmap+mlock | ok | 11.66 | 0.31 | 11.36 | 0.00 | 11.66 | 2048 | 81.6 / 15.16 |
| load_mode_dio | ok | 11.28 | 11.26 | 0.03 | 0.00 | 11.28 | 2048 | 56.7 / 14.37 |

bench: pp 89.00 tok/s, tg 15.33 tok/s (ok)
