## hf-unsloth-qwen3-6-35b-a3b-gguf-qwen3-6-35b-a3b-ud-iq2-m-gguf

### bigmodel on hf-unsloth-qwen3-6-35b-a3b-gguf-qwen3-6-35b-a3b-ud-iq2-m-gguf (x86_64, 4 cpus, 15.6 GiB)

loaded: yes, any OOM: no

| arm | status | VmHWM GiB | RssAnon GiB | RssFile GiB | RssShmem GiB | time -v GiB | n_ctx | pp / tg tok/s |
|---|---|---|---|---|---|---|---|---|
| default | ok | 11.14 | 0.65 | 10.76 | 0.00 | 11.14 | 2048 | 34.2 / 7.32 |
| load_mode_none | ok | 11.14 | 11.11 | 0.03 | 0.00 | 11.14 | 2048 | 33.9 / 7.40 |
| load_mode_mmap | ok | 11.14 | 0.65 | 10.76 | 0.00 | 11.14 | 2048 | 35.9 / 7.38 |
| load_mode_mlock | ok | 10.50 | 10.48 | 0.03 | 0.00 | 10.50 | 2048 | 17.8 / 6.92 |
| load_mode_mmap+mlock | ok | 11.14 | 0.65 | 10.76 | 0.00 | 11.14 | 2048 | 36.4 / 7.45 |
| load_mode_dio | ok | 10.50 | 10.48 | 0.03 | 0.00 | 10.50 | 2048 | 19.6 / 7.23 |

bench: pp 49.40 tok/s, tg 7.50 tok/s (ok)
