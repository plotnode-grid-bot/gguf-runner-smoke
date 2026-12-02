## hf-unsloth-lfm2-5-24b-a2b-gguf-lfm2-5-24b-a2b-ud-q3-k-xl-gguf

### bigmodel on hf-unsloth-lfm2-5-24b-a2b-gguf-lfm2-5-24b-a2b-ud-q3-k-xl-gguf (x86_64, 4 cpus, 15.6 GiB)

loaded: yes, any OOM: no

| arm | status | VmHWM GiB | RssAnon GiB | RssFile GiB | RssShmem GiB | time -v GiB | n_ctx | pp / tg tok/s |
|---|---|---|---|---|---|---|---|---|
| default | ok | 10.40 | 0.18 | 10.22 | 0.00 | 10.39 | 2048 | 90.0 / 13.34 |
| load_mode_none | ok | 10.34 | 10.31 | 0.03 | 0.00 | 10.34 | 2048 | 55.5 / 13.56 |
| load_mode_mmap | ok | 10.40 | 0.18 | 10.22 | 0.00 | 10.39 | 2048 | 90.5 / 14.57 |
| load_mode_mlock | ok | 10.39 | 10.36 | 0.03 | 0.00 | 10.39 | 2048 | 89.6 / 13.59 |
| load_mode_mmap+mlock | ok | 10.40 | 0.18 | 10.22 | 0.00 | 10.39 | 2048 | 91.0 / 14.80 |
| load_mode_dio | ok | 10.39 | 10.37 | 0.03 | 0.00 | 10.39 | 2048 | 88.0 / 15.06 |

bench: pp 109.24 tok/s, tg 13.90 tok/s (ok)
