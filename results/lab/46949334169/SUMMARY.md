## hf-mradermacher-strand-rust-coder-14b-v1-gguf-strand-rust-coder

### bigmodel on hf-mradermacher-strand-rust-coder-14b-v1-gguf-strand-rust-coder (x86_64, 4 cpus, 15.6 GiB)

loaded: yes, any OOM: no

| arm | status | VmHWM GiB | RssAnon GiB | RssFile GiB | RssShmem GiB | time -v GiB | n_ctx | pp / tg tok/s |
|---|---|---|---|---|---|---|---|---|
| default | ok | 14.53 | 6.44 | 8.40 | 0.00 | 14.53 | 2048 | 6.9 / 2.88 |
| load_mode_none | ok | 8.91 | 8.88 | 0.03 | 0.00 | 8.91 | 2048 | 7.0 / 3.11 |
| load_mode_mmap | ok | 14.74 | 6.46 | 8.40 | 0.00 | 14.74 | 2048 | 6.8 / 2.90 |
| load_mode_mlock | ok | 8.91 | 8.88 | 0.03 | 0.00 | 8.91 | 2048 | 7.0 / 3.18 |
| load_mode_mmap+mlock | ok | 14.75 | 6.48 | 8.40 | 0.00 | 14.75 | 2048 | 6.8 / 2.85 |
| load_mode_dio | ok | 8.70 | 8.67 | 0.03 | 0.00 | 8.70 | 2048 | 7.0 / 3.17 |

bench: pp 6.94 tok/s, tg 3.24 tok/s (ok)
