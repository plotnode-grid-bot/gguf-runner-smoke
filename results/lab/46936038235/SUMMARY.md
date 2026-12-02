## qwen35-4b

### probe on qwen35-4b (aarch64, 4 cpus, 15.6 GiB)

- lscpu: {"architecture": "aarch64", "cpus": "4", "online_list": "0-3", "model_name": "Neoverse-N2", "threads_per_core": "1", "cores_per_socket": "4", "sockets": "1", "l3_cache": "128 MiB (1 instance)"}
- rustc: rustc 1.100.1 (20ddd0171 2026-11-25)
- docker: Docker version 28.0.4, build b8034c0
- image: {"ImageOS": "ubuntu24-arm64", "ImageVersion": "20261129.199.1", "RUNNER_OS": "Linux", "RUNNER_ARCH": "ARM64", "RUNNER_NAME": "GitHub Actions 1000011825"}
- llama binaries: LICENSE, ggml-rpc-server, llama, llama-batched-bench, llama-bench, llama-cli, llama-completion, llama-connect, llama-fit-params, llama-gemma3-cli, llama-gguf-split, llama-imatrix, llama-llava-cli, llama-minicpmv-cli, llama-mtmd-cli, llama-mtmd-debug, llama-perplexity, llama-quantize, llama-qwen2vl-cli, llama-results, llama-server, llama-tokenize, llama-tts
- llama-cli: present=True; flags found: --load-mode -lm --cache-ram --ctx-checkpoints --swa-checkpoints -fit --fit -ctk -ctv -np --flash-attn --perf --log-file --reasoning --single-turn --simple-io --no-display-prompt -sysf --ctx-size --threads-batch --no-warmup; not found: --no-mmap --mmap --mlock
- llama-server: present=True; flags found: --load-mode --cache-ram --ctx-checkpoints -fit -ctk -ctv -np --cache-prompt --no-webui --host --port --reasoning --kv-unified --cont-batching --slots --metrics; not found: -
- llama-bench: present=True; flags found: -t -p -n -r -o -ngl --load-mode --no-warmup -ctk -ctv -fa; not found: -
- llama-batched-bench: present=True; flags found: -npp -ntg -npl -c -t -ngl --output-format --kv-unified; not found: -

### threads on qwen35-4b (aarch64, 4 cpus, 15.6 GiB)

| threads | prompt tok/s | generation tok/s | status |
|---|---|---|---|
| 1 | 9.41 | 3.03 | ok |
| 2 | 18.81 | 5.75 | ok |
| 3 | 27.32 | 8.41 | ok |
| 4 | 36.46 | 10.37 | ok |

### determinism on qwen35-4b (aarch64, 4 cpus, 15.6 GiB)

| pair | identical | first differing char |
|---|---|---|
| t4_run1_vs_t4_run2 | yes | - |
| t1_run1_vs_t1_run2 | yes | - |
| t4_run1_vs_t1_run1 | yes | - |

- t4_run1 sha256 `9062ae26e80ad709`
- t4_run2 sha256 `9062ae26e80ad709`
- t1_run1 sha256 `9062ae26e80ad709`
- t1_run2 sha256 `9062ae26e80ad709`

### memory on qwen35-4b (aarch64, 4 cpus, 15.6 GiB)

| arm | status | VmHWM GiB | RssAnon GiB | RssFile GiB | RssShmem GiB | time -v GiB | n_ctx | pp / tg tok/s |
|---|---|---|---|---|---|---|---|---|
| default | ok | 5.71 | 3.02 | 2.82 | 0.00 | 5.71 | 2048 | 36.0 / 10.05 |
| load_mode_none | ok | 3.54 | 3.52 | 0.02 | 0.00 | 3.54 | 2048 | 36.5 / 10.07 |
| load_mode_mmap | ok | 5.71 | 3.02 | 2.82 | 0.00 | 5.71 | 2048 | 36.0 / 9.93 |
| load_mode_mlock | ok | 3.54 | 3.52 | 0.02 | 0.00 | 3.54 | 2048 | 36.4 / 9.97 |
| load_mode_mmap+mlock | ok | 5.71 | 3.02 | 2.82 | 0.00 | 5.71 | 2048 | 36.1 / 10.00 |
| load_mode_dio | ok | 3.54 | 3.52 | 0.02 | 0.00 | 3.54 | 2048 | 36.5 / 10.12 |
| cache_ram_0 | ok | 5.71 | 3.02 | 2.82 | 0.00 | 5.71 | 2048 | 36.2 / 9.90 |
| ctx_checkpoints_0 | ok | 5.62 | 2.92 | 2.82 | 0.00 | 5.62 | 2048 | 36.5 / 10.03 |
| ctx_2048 (= default) | ok | 5.71 | 3.02 | 2.82 | 0.00 | 5.71 | 2048 | 36.0 / 10.05 |
| ctx_4096 | ok | 5.77 | 3.08 | 2.82 | 0.00 | 5.77 | 4096 | 36.3 / 10.01 |
| ctx_8192 | ok | 5.90 | 3.20 | 2.82 | 0.00 | 5.90 | 8192 | 36.2 / 10.13 |
| fit_off | ok | 5.70 | 3.01 | 2.82 | 0.00 | 5.70 | 2048 | 36.3 / 10.23 |
| kv_q8_0 | ok | 5.68 | 2.99 | 2.82 | 0.00 | 5.68 | 2048 | 38.9 / 10.09 |

## qwen35-9b

### probe on qwen35-9b (aarch64, 4 cpus, 15.6 GiB)

- lscpu: {"architecture": "aarch64", "cpus": "4", "online_list": "0-3", "model_name": "Neoverse-N2", "threads_per_core": "1", "cores_per_socket": "4", "sockets": "1", "l3_cache": "128 MiB (1 instance)"}
- rustc: rustc 1.100.1 (20ddd0171 2026-11-25)
- docker: Docker version 28.0.4, build b8034c0
- image: {"ImageOS": "ubuntu24-arm64", "ImageVersion": "20261129.199.1", "RUNNER_OS": "Linux", "RUNNER_ARCH": "ARM64", "RUNNER_NAME": "GitHub Actions 1000011826"}
- llama binaries: LICENSE, ggml-rpc-server, llama, llama-batched-bench, llama-bench, llama-cli, llama-completion, llama-connect, llama-fit-params, llama-gemma3-cli, llama-gguf-split, llama-imatrix, llama-llava-cli, llama-minicpmv-cli, llama-mtmd-cli, llama-mtmd-debug, llama-perplexity, llama-quantize, llama-qwen2vl-cli, llama-results, llama-server, llama-tokenize, llama-tts
- llama-cli: present=True; flags found: --load-mode -lm --cache-ram --ctx-checkpoints --swa-checkpoints -fit --fit -ctk -ctv -np --flash-attn --perf --log-file --reasoning --single-turn --simple-io --no-display-prompt -sysf --ctx-size --threads-batch --no-warmup; not found: --no-mmap --mmap --mlock
- llama-server: present=True; flags found: --load-mode --cache-ram --ctx-checkpoints -fit -ctk -ctv -np --cache-prompt --no-webui --host --port --reasoning --kv-unified --cont-batching --slots --metrics; not found: -
- llama-bench: present=True; flags found: -t -p -n -r -o -ngl --load-mode --no-warmup -ctk -ctv -fa; not found: -
- llama-batched-bench: present=True; flags found: -npp -ntg -npl -c -t -ngl --output-format --kv-unified; not found: -

### threads on qwen35-9b (aarch64, 4 cpus, 15.6 GiB)

| threads | prompt tok/s | generation tok/s | status |
|---|---|---|---|
| 1 | 5.31 | 1.65 | ok |
| 2 | 10.73 | 3.19 | ok |
| 3 | 15.77 | 4.65 | ok |
| 4 | 20.51 | 5.86 | ok |

### determinism on qwen35-9b (aarch64, 4 cpus, 15.6 GiB)

| pair | identical | first differing char |
|---|---|---|
| t4_run1_vs_t4_run2 | yes | - |
| t1_run1_vs_t1_run2 | yes | - |
| t4_run1_vs_t1_run1 | no | 882 |

- t4_run1 sha256 `9a53c8de14336f70`
- t4_run2 sha256 `9a53c8de14336f70`
- t1_run1 sha256 `7388d7ec50bb74ce`
- t1_run2 sha256 `7388d7ec50bb74ce`

### memory on qwen35-9b (aarch64, 4 cpus, 15.6 GiB)

| arm | status | VmHWM GiB | RssAnon GiB | RssFile GiB | RssShmem GiB | time -v GiB | n_ctx | pp / tg tok/s |
|---|---|---|---|---|---|---|---|---|
| default | ok | 10.79 | 5.31 | 5.76 | 0.00 | 10.79 | 2048 | 20.6 / 5.74 |
| load_mode_none | ok | 5.89 | 5.87 | 0.02 | 0.00 | 5.89 | 2048 | 20.6 / 5.80 |
| load_mode_mmap | ok | 10.79 | 5.31 | 5.76 | 0.00 | 10.79 | 2048 | 20.5 / 5.78 |
| load_mode_mlock | ok | 5.89 | 5.87 | 0.02 | 0.00 | 5.89 | 2048 | 20.5 / 5.80 |
| load_mode_mmap+mlock | ok | 10.79 | 5.31 | 5.76 | 0.00 | 10.79 | 2048 | 20.5 / 5.74 |
| load_mode_dio | ok | 5.89 | 5.87 | 0.02 | 0.00 | 5.89 | 2048 | 20.6 / 5.77 |
| cache_ram_0 | ok | 10.79 | 5.31 | 5.76 | 0.00 | 10.79 | 2048 | 20.5 / 5.72 |
| ctx_checkpoints_0 | ok | 10.79 | 5.22 | 5.76 | 0.00 | 10.79 | 2048 | 20.5 / 5.67 |
| ctx_2048 (= default) | ok | 10.79 | 5.31 | 5.76 | 0.00 | 10.79 | 2048 | 20.6 / 5.74 |
| ctx_4096 | ok | 10.79 | 5.37 | 5.76 | 0.00 | 10.79 | 4096 | 20.5 / 5.81 |
| ctx_8192 | ok | 10.79 | 5.50 | 5.76 | 0.00 | 10.79 | 8192 | 20.5 / 5.73 |
| fit_off | ok | 10.79 | 5.30 | 5.76 | 0.00 | 10.79 | 2048 | 20.4 / 5.72 |
| kv_q8_0 | ok | 10.79 | 5.28 | 5.76 | 0.00 | 10.79 | 2048 | 21.2 / 5.78 |
