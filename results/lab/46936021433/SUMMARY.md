## ornith-1-5-9b

### probe on ornith-1-5-9b (x86_64, 4 cpus, 15.6 GiB)

- lscpu: {"architecture": "x86_64", "cpus": "4", "online_list": "0-3", "model_name": "AMD EPYC 9V74 80-Core Processor", "threads_per_core": "2", "cores_per_socket": "2", "sockets": "1", "hypervisor": "Microsoft", "l3_cache": "32 MiB (1 instance)"}
- rustc: rustc 1.100.0 (0ef1bc386 2026-11-09)
- docker: Docker version 29.4.2, build 055a478
- image: {"ImageOS": "ubuntu26", "ImageVersion": "20261122.9.1", "RUNNER_OS": "Linux", "RUNNER_ARCH": "X64", "RUNNER_NAME": "GitHub Actions 1000011823"}
- llama binaries: LICENSE, ggml-rpc-server, llama, llama-batched-bench, llama-bench, llama-cli, llama-completion, llama-connect, llama-fit-params, llama-gemma3-cli, llama-gguf-split, llama-imatrix, llama-llava-cli, llama-minicpmv-cli, llama-mtmd-cli, llama-mtmd-debug, llama-perplexity, llama-quantize, llama-qwen2vl-cli, llama-results, llama-server, llama-tokenize, llama-tts
- llama-cli: present=True; flags found: --load-mode -lm --cache-ram --ctx-checkpoints --swa-checkpoints -fit --fit -ctk -ctv -np --flash-attn --perf --log-file --reasoning --single-turn --simple-io --no-display-prompt -sysf --ctx-size --threads-batch --no-warmup; not found: --no-mmap --mmap --mlock
- llama-server: present=True; flags found: --load-mode --cache-ram --ctx-checkpoints -fit -ctk -ctv -np --cache-prompt --no-webui --host --port --reasoning --kv-unified --cont-batching --slots --metrics; not found: -
- llama-bench: present=True; flags found: -t -p -n -r -o -ngl --load-mode --no-warmup -ctk -ctv -fa; not found: -
- llama-batched-bench: present=True; flags found: -npp -ntg -npl -c -t -ngl --output-format --kv-unified; not found: -

### threads on ornith-1-5-9b (x86_64, 4 cpus, 15.6 GiB)

| threads | prompt tok/s | generation tok/s | status |
|---|---|---|---|
| 1 | 11.32 | 4.23 | ok |
| 2 | 21.74 | 6.53 | ok |
| 3 | 22.24 | 6.65 | ok |
| 4 | 22.77 | 6.02 | ok |

### determinism on ornith-1-5-9b (x86_64, 4 cpus, 15.6 GiB)

| pair | identical | first differing char |
|---|---|---|
| t4_run1_vs_t4_run2 | yes | - |
| t1_run1_vs_t1_run2 | yes | - |
| t4_run1_vs_t1_run1 | no | 883 |

- t4_run1 sha256 `4c35c28322623ab6`
- t4_run2 sha256 `4c35c28322623ab6`
- t1_run1 sha256 `48652b0456b43e85`
- t1_run2 sha256 `48652b0456b43e85`

### memory on ornith-1-5-9b (x86_64, 4 cpus, 15.6 GiB)

| arm | status | VmHWM GiB | RssAnon GiB | RssFile GiB | RssShmem GiB | time -v GiB | n_ctx | pp / tg tok/s |
|---|---|---|---|---|---|---|---|---|
| default | ok | 8.62 | 3.36 | 5.41 | 0.00 | 8.62 | 2048 | 21.8 / 6.00 |
| load_mode_none | ok | 5.65 | 5.62 | 0.03 | 0.00 | 5.65 | 2048 | 21.7 / 6.18 |
| load_mode_mmap | ok | 8.62 | 3.36 | 5.41 | 0.00 | 8.62 | 2048 | 21.6 / 5.83 |
| load_mode_mlock | ok | 5.65 | 5.62 | 0.03 | 0.00 | 5.65 | 2048 | 21.8 / 6.07 |
| load_mode_mmap+mlock | ok | 8.62 | 3.36 | 5.41 | 0.00 | 8.62 | 2048 | 21.3 / 5.84 |
| load_mode_dio | ok | 5.66 | 5.63 | 0.03 | 0.00 | 5.65 | 2048 | 21.9 / 6.14 |
| cache_ram_0 | ok | 8.62 | 3.36 | 5.41 | 0.00 | 8.62 | 2048 | 21.9 / 5.89 |
| ctx_checkpoints_0 | ok | 8.53 | 3.27 | 5.41 | 0.00 | 8.53 | 2048 | 22.6 / 5.99 |
| ctx_2048 (= default) | ok | 8.62 | 3.36 | 5.41 | 0.00 | 8.62 | 2048 | 21.8 / 6.00 |
| ctx_4096 | ok | 8.69 | 3.42 | 5.41 | 0.00 | 8.68 | 4096 | 21.6 / 5.92 |
| ctx_8192 | ok | 8.81 | 3.55 | 5.41 | 0.00 | 8.81 | 8192 | 21.9 / 5.72 |
| fit_off | ok | 8.61 | 3.35 | 5.41 | 0.00 | 8.61 | 2048 | 21.6 / 5.74 |
| kv_q8_0 | ok | 8.59 | 3.33 | 5.41 | 0.00 | 8.59 | 2048 | 21.2 / 5.62 |

## qwen35-4b

### probe on qwen35-4b (x86_64, 4 cpus, 15.3 GiB)

- lscpu: {"architecture": "x86_64", "cpus": "4", "online_list": "0-3", "model_name": "Intel(R) Xeon(R) 6975P-C", "threads_per_core": "2", "cores_per_socket": "2", "sockets": "1", "hypervisor": "KVM", "l3_cache": "480 MiB (1 instance)"}
- rustc: rustc 1.100.0 (0ef1bc386 2026-11-09)
- docker: Docker version 29.4.2, build 055a478
- image: {"ImageOS": "ubuntu26", "ImageVersion": "20261122.9.1", "RUNNER_OS": "Linux", "RUNNER_ARCH": "X64", "RUNNER_NAME": "GitHub Actions 1000011821"}
- llama binaries: LICENSE, ggml-rpc-server, llama, llama-batched-bench, llama-bench, llama-cli, llama-completion, llama-connect, llama-fit-params, llama-gemma3-cli, llama-gguf-split, llama-imatrix, llama-llava-cli, llama-minicpmv-cli, llama-mtmd-cli, llama-mtmd-debug, llama-perplexity, llama-quantize, llama-qwen2vl-cli, llama-results, llama-server, llama-tokenize, llama-tts
- llama-cli: present=True; flags found: --load-mode -lm --cache-ram --ctx-checkpoints --swa-checkpoints -fit --fit -ctk -ctv -np --flash-attn --perf --log-file --reasoning --single-turn --simple-io --no-display-prompt -sysf --ctx-size --threads-batch --no-warmup; not found: --no-mmap --mmap --mlock
- llama-server: present=True; flags found: --load-mode --cache-ram --ctx-checkpoints -fit -ctk -ctv -np --cache-prompt --no-webui --host --port --reasoning --kv-unified --cont-batching --slots --metrics; not found: -
- llama-bench: present=True; flags found: -t -p -n -r -o -ngl --load-mode --no-warmup -ctk -ctv -fa; not found: -
- llama-batched-bench: present=True; flags found: -npp -ntg -npl -c -t -ngl --output-format --kv-unified; not found: -

### threads on qwen35-4b (x86_64, 4 cpus, 15.3 GiB)

| threads | prompt tok/s | generation tok/s | status |
|---|---|---|---|
| 1 | 29.47 | 3.40 | ok |
| 2 | 56.20 | 6.10 | ok |
| 3 | 57.90 | 5.22 | ok |
| 4 | 68.55 | 6.47 | ok |

### determinism on qwen35-4b (x86_64, 4 cpus, 15.3 GiB)

| pair | identical | first differing char |
|---|---|---|
| t4_run1_vs_t4_run2 | yes | - |
| t1_run1_vs_t1_run2 | yes | - |
| t4_run1_vs_t1_run1 | no | 711 |

- t4_run1 sha256 `5d3ada2c83120ca4`
- t4_run2 sha256 `5d3ada2c83120ca4`
- t1_run1 sha256 `7c0d8de253443eb7`
- t1_run2 sha256 `7c0d8de253443eb7`

### memory on qwen35-4b (x86_64, 4 cpus, 15.3 GiB)

| arm | status | VmHWM GiB | RssAnon GiB | RssFile GiB | RssShmem GiB | time -v GiB | n_ctx | pp / tg tok/s |
|---|---|---|---|---|---|---|---|---|
| default | ok | 5.77 | 3.07 | 2.84 | 0.00 | 5.77 | 2048 | 69.4 / 6.41 |
| load_mode_none | ok | 3.61 | 3.57 | 0.03 | 0.00 | 3.60 | 2048 | 72.1 / 6.55 |
| load_mode_mmap | ok | 5.77 | 3.07 | 2.84 | 0.00 | 5.77 | 2048 | 68.8 / 6.48 |
| load_mode_mlock | ok | 3.60 | 3.57 | 0.03 | 0.00 | 3.60 | 2048 | 71.8 / 6.46 |
| load_mode_mmap+mlock | ok | 5.77 | 3.07 | 2.84 | 0.00 | 5.77 | 2048 | 70.8 / 6.49 |
| load_mode_dio | ok | 3.61 | 3.57 | 0.03 | 0.00 | 3.60 | 2048 | 67.8 / 6.49 |
| cache_ram_0 | ok | 5.77 | 3.07 | 2.84 | 0.00 | 5.77 | 2048 | 71.1 / 6.49 |
| ctx_checkpoints_0 | ok | 5.68 | 2.97 | 2.84 | 0.00 | 5.68 | 2048 | 76.6 / 6.55 |
| ctx_2048 (= default) | ok | 5.77 | 3.07 | 2.84 | 0.00 | 5.77 | 2048 | 69.4 / 6.41 |
| ctx_4096 | ok | 5.84 | 3.13 | 2.84 | 0.00 | 5.83 | 4096 | 71.5 / 6.60 |
| ctx_8192 | ok | 5.96 | 3.25 | 2.84 | 0.00 | 5.96 | 8192 | 74.4 / 6.66 |
| fit_off | ok | 5.76 | 3.06 | 2.84 | 0.00 | 5.76 | 2048 | 71.3 / 6.52 |
| kv_q8_0 | ok | 5.74 | 3.04 | 2.84 | 0.00 | 5.74 | 2048 | 71.9 / 6.48 |

## qwen35-9b

### probe on qwen35-9b (x86_64, 4 cpus, 15.3 GiB)

- lscpu: {"architecture": "x86_64", "cpus": "4", "online_list": "0-3", "model_name": "Intel(R) Xeon(R) 6975P-C", "threads_per_core": "2", "cores_per_socket": "2", "sockets": "1", "hypervisor": "KVM", "l3_cache": "480 MiB (1 instance)"}
- rustc: rustc 1.100.1 (20ddd0171 2026-11-25)
- docker: Docker version 29.4.2, build 055a478
- image: {"ImageOS": "ubuntu26", "ImageVersion": "20261129.15.1", "RUNNER_OS": "Linux", "RUNNER_ARCH": "X64", "RUNNER_NAME": "GitHub Actions 1000011822"}
- llama binaries: LICENSE, ggml-rpc-server, llama, llama-batched-bench, llama-bench, llama-cli, llama-completion, llama-connect, llama-fit-params, llama-gemma3-cli, llama-gguf-split, llama-imatrix, llama-llava-cli, llama-minicpmv-cli, llama-mtmd-cli, llama-mtmd-debug, llama-perplexity, llama-quantize, llama-qwen2vl-cli, llama-results, llama-server, llama-tokenize, llama-tts
- llama-cli: present=True; flags found: --load-mode -lm --cache-ram --ctx-checkpoints --swa-checkpoints -fit --fit -ctk -ctv -np --flash-attn --perf --log-file --reasoning --single-turn --simple-io --no-display-prompt -sysf --ctx-size --threads-batch --no-warmup; not found: --no-mmap --mmap --mlock
- llama-server: present=True; flags found: --load-mode --cache-ram --ctx-checkpoints -fit -ctk -ctv -np --cache-prompt --no-webui --host --port --reasoning --kv-unified --cont-batching --slots --metrics; not found: -
- llama-bench: present=True; flags found: -t -p -n -r -o -ngl --load-mode --no-warmup -ctk -ctv -fa; not found: -
- llama-batched-bench: present=True; flags found: -npp -ntg -npl -c -t -ngl --output-format --kv-unified; not found: -

### threads on qwen35-9b (x86_64, 4 cpus, 15.3 GiB)

| threads | prompt tok/s | generation tok/s | status |
|---|---|---|---|
| 1 | 17.25 | 1.95 | ok |
| 2 | 34.13 | 3.67 | ok |
| 3 | 35.34 | 3.14 | ok |
| 4 | 41.56 | 3.82 | ok |

### determinism on qwen35-9b (x86_64, 4 cpus, 15.3 GiB)

| pair | identical | first differing char |
|---|---|---|
| t4_run1_vs_t4_run2 | yes | - |
| t1_run1_vs_t1_run2 | yes | - |
| t4_run1_vs_t1_run1 | yes | - |

- t4_run1 sha256 `7388d7ec50bb74ce`
- t4_run2 sha256 `7388d7ec50bb74ce`
- t1_run1 sha256 `7388d7ec50bb74ce`
- t1_run2 sha256 `7388d7ec50bb74ce`

### memory on qwen35-9b (x86_64, 4 cpus, 15.3 GiB)

| arm | status | VmHWM GiB | RssAnon GiB | RssFile GiB | RssShmem GiB | time -v GiB | n_ctx | pp / tg tok/s |
|---|---|---|---|---|---|---|---|---|
| default | ok | 10.90 | 5.41 | 5.78 | 0.00 | 10.90 | 2048 | 41.6 / 3.85 |
| load_mode_none | ok | 6.00 | 5.97 | 0.03 | 0.00 | 6.00 | 2048 | 40.8 / 3.92 |
| load_mode_mmap | ok | 10.90 | 5.41 | 5.78 | 0.00 | 10.90 | 2048 | 42.4 / 3.83 |
| load_mode_mlock | ok | 6.00 | 5.97 | 0.03 | 0.00 | 6.00 | 2048 | 41.6 / 3.92 |
| load_mode_mmap+mlock | ok | 10.90 | 5.41 | 5.78 | 0.00 | 10.90 | 2048 | 40.9 / 3.81 |
| load_mode_dio | ok | 6.00 | 5.97 | 0.03 | 0.00 | 6.00 | 2048 | 40.4 / 3.88 |
| cache_ram_0 | ok | 10.90 | 5.41 | 5.78 | 0.00 | 10.90 | 2048 | 40.9 / 3.84 |
| ctx_checkpoints_0 | ok | 10.90 | 5.32 | 5.78 | 0.00 | 10.90 | 2048 | 44.1 / 3.88 |
| ctx_2048 (= default) | ok | 10.90 | 5.41 | 5.78 | 0.00 | 10.90 | 2048 | 41.6 / 3.85 |
| ctx_4096 | ok | 10.90 | 5.47 | 5.78 | 0.00 | 10.90 | 4096 | 40.9 / 3.90 |
| ctx_8192 | ok | 10.90 | 5.59 | 5.78 | 0.00 | 10.90 | 8192 | 41.9 / 3.89 |
| fit_off | ok | 10.90 | 5.40 | 5.78 | 0.00 | 10.90 | 2048 | 40.7 / 3.88 |
| kv_q8_0 | ok | 10.90 | 5.38 | 5.78 | 0.00 | 10.90 | 2048 | 41.1 / 3.85 |
