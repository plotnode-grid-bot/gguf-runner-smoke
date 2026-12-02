## hf-qwen-qwen2-5-coder-14b-instruct-gguf-qwen2-5-coder-14b-instr

### bigmodel on hf-qwen-qwen2-5-coder-14b-instruct-gguf-qwen2-5-coder-14b-instr (x86_64, 4 cpus, 15.6 GiB)

loaded: yes, any OOM: no

| arm | status | VmHWM GiB | RssAnon GiB | RssFile GiB | RssShmem GiB | time -v GiB | n_ctx | pp / tg tok/s |
|---|---|---|---|---|---|---|---|---|
| default | ok | 14.40 | 6.47 | 8.40 | 0.00 | 14.40 | 2048 | 11.3 / 3.14 |
| load_mode_none | ok | 8.91 | 8.88 | 0.03 | 0.00 | 8.91 | 2048 | 11.7 / 3.40 |
| load_mode_mmap | ok | 14.76 | 6.47 | 8.40 | 0.00 | 14.76 | 2048 | 11.5 / 3.09 |
| load_mode_mlock | ok | 8.91 | 8.88 | 0.03 | 0.00 | 8.91 | 2048 | 11.7 / 3.28 |
| load_mode_mmap+mlock | ok | 14.86 | 6.48 | 8.40 | 0.00 | 14.86 | 2048 | 11.6 / 3.08 |
| load_mode_dio | ok | 8.46 | 8.44 | 0.03 | 0.00 | 8.46 | 2048 | 11.8 / 3.36 |

bench: pp 11.81 tok/s, tg 3.39 tok/s (ok)
