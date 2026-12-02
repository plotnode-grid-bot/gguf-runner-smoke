## hf-unsloth-gemma-4-26b-a4b-it-gguf-gemma-4-26b-a4b-it-ud-iq3-xx

### bigmodel on hf-unsloth-gemma-4-26b-a4b-it-gguf-gemma-4-26b-a4b-it-ud-iq3-xx (x86_64, 4 cpus, 15.3 GiB)

loaded: yes, any OOM: no

| arm | status | VmHWM GiB | RssAnon GiB | RssFile GiB | RssShmem GiB | time -v GiB | n_ctx | pp / tg tok/s |
|---|---|---|---|---|---|---|---|---|
| default | ok | 14.21 | 6.36 | 10.66 | 0.00 | 14.21 | 2048 | 35.3 / 5.27 |
| load_mode_none | ok | 11.83 | 11.81 | 0.03 | 0.00 | 11.83 | 2048 | 37.7 / 5.09 |
| load_mode_mmap | ok | 14.55 | 6.36 | 10.66 | 0.00 | 14.55 | 2048 | 29.1 / 4.98 |
| load_mode_mlock | ok | 11.84 | 11.81 | 0.03 | 0.00 | 11.84 | 2048 | 37.5 / 5.00 |
| load_mode_mmap+mlock | ok | 14.60 | 6.36 | 10.66 | 0.00 | 14.60 | 2048 | 37.8 / 4.96 |
| load_mode_dio | ok | 11.85 | 11.81 | 0.03 | 0.00 | 11.84 | 2048 | 36.8 / 5.09 |

bench: pp 46.50 tok/s, tg 5.59 tok/s (ok)
