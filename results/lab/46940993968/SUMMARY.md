## hf-unsloth-gemma-4-26b-a4b-it-gguf-gemma-4-26b-a4b-it-ud-q3-k-m

### bigmodel on hf-unsloth-gemma-4-26b-a4b-it-gguf-gemma-4-26b-a4b-it-ud-q3-k-m (x86_64, 4 cpus, 15.3 GiB)

loaded: yes, any OOM: no

| arm | status | VmHWM GiB | RssAnon GiB | RssFile GiB | RssShmem GiB | time -v GiB | n_ctx | pp / tg tok/s |
|---|---|---|---|---|---|---|---|---|
| default | ok | 14.34 | 6.84 | 11.88 | 0.00 | 14.34 | 2048 | 29.9 / 5.22 |
| load_mode_none | ok | 13.22 | 13.20 | 0.03 | 0.00 | 13.22 | 2048 | 40.5 / 5.31 |
| load_mode_mmap | ok | 14.58 | 6.84 | 11.88 | 0.00 | 14.58 | 2048 | 26.7 / 5.27 |
| load_mode_mlock | ok | 13.23 | 13.20 | 0.03 | 0.00 | 13.23 | 2048 | 40.3 / 5.32 |
| load_mode_mmap+mlock | ok | 14.61 | 6.84 | 11.88 | 0.00 | 14.61 | 2048 | 33.3 / 5.27 |
| load_mode_dio | ok | 13.21 | 13.20 | 0.03 | 0.00 | 13.21 | 2048 | 40.5 / 5.37 |

bench: pp 52.27 tok/s, tg 5.60 tok/s (ok)
