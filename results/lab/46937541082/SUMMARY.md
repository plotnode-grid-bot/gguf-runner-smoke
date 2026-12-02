## hf-unsloth-gemma-4-12b-it-gguf-gemma-4-12b-it-q4-k-m-gguf

### bigmodel on hf-unsloth-gemma-4-12b-it-gguf-gemma-4-12b-it-q4-k-m-gguf (x86_64, 4 cpus, 15.6 GiB)

loaded: yes, any OOM: no

| arm | status | VmHWM GiB | RssAnon GiB | RssFile GiB | RssShmem GiB | time -v GiB | n_ctx | pp / tg tok/s |
|---|---|---|---|---|---|---|---|---|
| default | ok | 12.88 | 6.23 | 6.66 | 0.00 | 12.88 | 2048 | 10.6 / 2.81 |
| load_mode_none | ok | 7.99 | 7.96 | 0.03 | 0.00 | 7.99 | 2048 | 11.2 / 2.99 |
| load_mode_mmap | ok | 12.88 | 6.23 | 6.66 | 0.00 | 12.88 | 2048 | 10.7 / 2.77 |
| load_mode_mlock | ok | 7.92 | 7.89 | 0.03 | 0.00 | 7.92 | 2048 | 11.0 / 2.88 |
| load_mode_mmap+mlock | ok | 12.88 | 6.23 | 6.66 | 0.00 | 12.88 | 2048 | 10.5 / 2.81 |
| load_mode_dio | ok | 7.99 | 7.96 | 0.03 | 0.00 | 7.99 | 2048 | 10.6 / 2.88 |

bench: pp 11.15 tok/s, tg 3.01 tok/s (ok)
