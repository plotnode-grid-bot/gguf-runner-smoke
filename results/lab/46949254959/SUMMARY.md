## hf-unsloth-qwen3-coder-30b-a3b-instruct-gguf-qwen3-coder-30b-a3

### bigmodel on hf-unsloth-qwen3-coder-30b-a3b-instruct-gguf-qwen3-coder-30b-a3 (x86_64, 4 cpus, 15.6 GiB)

loaded: yes, any OOM: no

| arm | status | VmHWM GiB | RssAnon GiB | RssFile GiB | RssShmem GiB | time -v GiB | n_ctx | pp / tg tok/s |
|---|---|---|---|---|---|---|---|---|
| default | ok | 12.30 | 0.31 | 11.99 | 0.00 | 12.30 | 2048 | 44.8 / 6.32 |
| load_mode_none | ok | 11.77 | 11.74 | 0.03 | 0.00 | 11.77 | 2048 | 25.1 / 6.02 |
| load_mode_mmap | ok | 12.30 | 0.31 | 11.99 | 0.00 | 12.30 | 2048 | 46.6 / 6.34 |
| load_mode_mlock | ok | 12.29 | 12.27 | 0.03 | 0.00 | 12.29 | 2048 | 42.5 / 6.46 |
| load_mode_mmap+mlock | ok | 12.30 | 0.31 | 11.99 | 0.00 | 12.30 | 2048 | 47.4 / 6.49 |
| load_mode_dio | ok | 11.81 | 11.79 | 0.03 | 0.00 | 11.81 | 2048 | 23.6 / 6.22 |

bench: pp 52.32 tok/s, tg 6.94 tok/s (ok)
