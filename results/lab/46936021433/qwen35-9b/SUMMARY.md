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
