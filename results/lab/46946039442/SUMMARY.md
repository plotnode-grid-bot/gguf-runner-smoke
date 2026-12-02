## hf-unsloth-gpt-oss-20b-gguf-gpt-oss-20b-q4-k-m-gguf

### bigmodel on hf-unsloth-gpt-oss-20b-gguf-gpt-oss-20b-q4-k-m-gguf (aarch64, 4 cpus, 15.6 GiB)

loaded: yes, any OOM: no

| arm | status | VmHWM GiB | RssAnon GiB | RssFile GiB | RssShmem GiB | time -v GiB | n_ctx | pp / tg tok/s |
|---|---|---|---|---|---|---|---|---|
| default | ok | 14.59 | 10.32 | 10.84 | 0.00 | 14.59 | 2048 | 15.6 / 12.03 |
| load_mode_none | ok | 11.06 | 11.05 | 0.02 | 0.00 | 11.06 | 2048 | 19.5 / 12.47 |
| load_mode_mmap | ok | 14.69 | 10.29 | 10.84 | 0.00 | 14.69 | 2048 | 12.8 / 12.17 |
| load_mode_mlock | ok | 11.06 | 11.05 | 0.02 | 0.00 | 11.06 | 2048 | 19.6 / 12.63 |
| load_mode_mmap+mlock | ok | 14.89 | 10.33 | 10.72 | 0.00 | 14.89 | 2048 | 16.7 / 12.06 |
| load_mode_dio | ok | 11.06 | 11.05 | 0.02 | 0.00 | 11.06 | 2048 | 19.8 / 12.44 |

bench: pp 19.22 tok/s, tg 14.04 tok/s (ok)
