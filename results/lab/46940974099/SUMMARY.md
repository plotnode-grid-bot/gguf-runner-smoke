## hf-unsloth-gpt-oss-20b-gguf-gpt-oss-20b-q4-k-m-gguf

### bigmodel on hf-unsloth-gpt-oss-20b-gguf-gpt-oss-20b-q4-k-m-gguf (x86_64, 4 cpus, 15.6 GiB)

loaded: yes, any OOM: no

| arm | status | VmHWM GiB | RssAnon GiB | RssFile GiB | RssShmem GiB | time -v GiB | n_ctx | pp / tg tok/s |
|---|---|---|---|---|---|---|---|---|
| default | ok | 14.71 | 9.73 | 10.86 | 0.00 | 14.71 | 2048 | 17.6 / 10.09 |
| load_mode_none | ok | 10.97 | 10.94 | 0.03 | 0.00 | 10.97 | 2048 | 18.3 / 10.62 |
| load_mode_mmap | ok | 14.95 | 9.78 | 10.86 | 0.00 | 14.95 | 2048 | 17.9 / 9.96 |
| load_mode_mlock | ok | 11.07 | 11.05 | 0.03 | 0.00 | 11.07 | 2048 | 22.1 / 10.38 |
| load_mode_mmap+mlock | ok | 14.94 | 9.77 | 10.86 | 0.00 | 14.94 | 2048 | 17.9 / 9.78 |
| load_mode_dio | ok | 11.08 | 11.05 | 0.03 | 0.00 | 11.08 | 2048 | 22.4 / 10.42 |

bench: pp 21.52 tok/s, tg 10.93 tok/s (ok)
