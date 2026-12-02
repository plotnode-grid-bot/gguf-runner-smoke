# Lab: measure the engine

The lab measures llama.cpp on GitHub-hosted runners. It answers questions like "how much memory does this model take" and "does a second thread help". It does not grade models. No model-written code is compiled or run here. The only things that run are the llama.cpp binaries and the scripts in this directory.

Start it by hand: Actions, gguf-lab, Run workflow. Results are JSON.

## Run it

```
gh workflow run gguf-lab.yml -f experiment=probe       -f models=qwen35-9b -f runner=x64
gh workflow run gguf-lab.yml -f experiment=threads     -f models=qwen35-9b -f runner=x64
gh workflow run gguf-lab.yml -f experiment=determinism -f models=qwen35-9b -f runner=x64
gh workflow run gguf-lab.yml -f experiment=memory      -f models=qwen35-9b -f runner=x64
gh workflow run gguf-lab.yml -f experiment=batched     -f models=qwen35-9b -f runner=x64
gh workflow run gguf-lab.yml -f experiment=server      -f models=qwen35-9b -f runner=x64
gh workflow run gguf-lab.yml -f experiment=all-light   -f models=qwen35-9b,qwen3-8b -f runner=arm64
gh workflow run gguf-lab.yml -f experiment=bigmodel    -f hf_repo=OWNER/NAME-GGUF -f hf_file=NAME-Q4_K_M.gguf
gh workflow run gguf-lab.yml -f experiment=bigmodel    -f models=some-pool-id
```

Add `-f publish=false` to keep the results in the run artifact only. Add `--ref <branch>` to run the workflow file from a branch.

| Input | Meaning |
| --- | --- |
| experiment | One of the seven below, or `all-light` (probe, threads, determinism, memory) |
| models | Comma list of ids from `models.json` or `pool.json`. One matrix job per model. Default `qwen35-9b` |
| runner | `x64` runs on `ubuntu-26.04`, which is what `ubuntu-latest` resolved to on 2026-12-02. `arm64` runs on `ubuntu-24.04-arm`. `x64-24.04` is a fallback label if `ubuntu-26.04` is not accepted |
| hf_repo, hf_file | `bigmodel` only. A model that is not in the json files. No size cap. Split files (`-00001-of-0000N.gguf`) fetch every part |
| publish | Commit `results/lab/<run id>/` to the branch the run used |

## Where results land

Each job writes `lab-out/<model id>/` and uploads it as artifact `lab-<model id>`. If publish is on, one final job copies every artifact to `results/lab/<run id>/<model id>/` and commits. Only that job has `contents: write`. It runs `git pull --rebase` and tries the push up to 5 times.

Per model:

- `<experiment>.json`: `{"meta", "experiment", "result"}`.
- `SUMMARY.md`: tables, also shown in the job summary.
- `raw/<experiment>/`: stdout, stderr, llama log, `time -v` file per arm, and for probe the full `--help` texts. Files over 200 KB are cut in the middle.

`meta` always has: run id, sha, model id, gguf size and sha256, machine (arch, CPU model, nproc, `lscpu` core and thread layout, MemTotal, runner image), llama build, protocol.

## The arm record

Every arm has `ok`, `exit_code`, `error`, plus `signal`, `oom`, `timed_out`.

- `ok` is true only for exit code 0.
- An out-of-memory kill (exit 137, or signal 9) sets `oom: true` and leaves `error` empty. It is a result.
- `error` is for real trouble: a non-zero exit that is not a kill, a timeout, a harness bug.
- An arm whose flag is missing in the build is `{"skipped": "flag not in this build"}`.
- No arm can fail the job. The job is green when the lab ran. Read the JSON.

Every experiment reads `--help` first and uses a flag only if it is listed. Flags that are optional for a plain run (for example `--perf`) are dropped and named in `dropped_flags`.

## Memory numbers

A Python sampler starts the process and reads `/proc/<pid>/status` every 0.25 s. It covers the process and its children. It reports the peak of `VmHWM`, `VmRSS`, `RssAnon`, `RssFile`, `RssShmem` (and `VmSwap`), in kB, under `peak_kb`. `/usr/bin/time -v` is the cross-check: its `Maximum resident set size` is under `time_v.max_rss_kb`. A process can die between two samples, so the `time -v` number can be higher.

With the default load mode the weights are memory-mapped, so most of the model shows up as `RssFile` (page cache), not `RssAnon`.

## Experiments

Fixed prompt for generation arms: `tasks/rung2/prompts/grid_walk.txt` with `prompts/system-rust.txt`, `--temp 0 --seed 1`, `-n 128` unless stated, `-ngl 0`, 4 threads, context 2048 unless stated. Same flags as `scripts/arena.sh` except `-n`.

1. **probe**: `lscpu`, CPU flags, `nproc`, `free -m`, `df -hT`, `lsblk`, swap, cgroup memory limit, runner image, `rustc`, `docker`, binaries in the tarball, and the full `--help` of llama-cli, llama-server, llama-bench and llama-batched-bench. `probe.json` has a `flags_of_interest` table per binary.
2. **threads**: `llama-bench -p 512 -n 128 -r 2 -o json` at `-t 1,2,3,4`. `result.table` has prompt and generation tok/s per thread count.
3. **determinism**: `-n 256` four times: twice at `-t 4`, twice at `-t 1`. `result.comparison` has the sha256 of each completion, whether each pair is identical, and the first differing character offset. The 4 vs 1 thread pair may differ for honest reasons (float sums in a different order). The same-thread pairs should not.
4. **memory**: one generation per arm: `default`, one arm per load mode the build offers, `cache_ram_0`, `ctx_checkpoints_0`, `ctx_2048` (same as default), `ctx_4096`, `ctx_8192`, `fit_off`, `kv_q8_0`. Each arm records peak memory fields, `time -v`, prompt and generation tok/s, and `n_ctx` from the log. Use `n_ctx.effective` (the slot context). It can be smaller than requested when a model's training context is smaller.
5. **batched**: `llama-batched-bench -npp 512 -ntg 128 -npl N -c 8192`, one process per N in 1, 2, 4, so each level has its own peak memory. `total_tps` is all tokens over total time. `gen_tps` is generated tokens over generation time. If the build has no `llama-batched-bench`, it starts `llama-server -np 4` and sends 1, 2 and 4 concurrent `/completion` requests with `n_predict` 128 and `cache_prompt` off, and reports generated tokens over wall time.
6. **server**: six prompts in the order A B C A B C (three rung2 task prompts, each twice, same system prompt). Cold `llama-cli`, one process per prompt, against one `llama-server` with `cache_prompt: true`. The server prompt goes through `/apply-template` first, so both sides use the chat template. Per request: wall time, prompt tokens evaluated (`timings.prompt_n`), tokens reused from cache (`timings.cache_n`), `tokens_cached`, generation tok/s, `stop_type`, `stopped_limit`. The server binds to 127.0.0.1 and is always killed at the end. The `/completion` prompt may get a second BOS token from the template. This does not matter for speed or cache numbers.
7. **bigmodel**: no size cap on the download. Runs memory arms `default` and the load modes, then `llama-bench -p 512 -n 64 -r 1`. `result.loaded` and `result.any_oom` give the answer in one line. Memory arm logs go in `raw/memory/`.

## Flags in llama.cpp b12904

Checked on the real b12904 x64 help text (saved in `lab/fixtures/help-*.txt`).

| Flag | In b12904? |
| --- | --- |
| `--load-mode` / `-lm` with `auto none mmap mlock mmap+mlock dio` | yes (cli, server, bench, batched-bench) |
| `--no-mmap`, `--mlock`, `--mmap` | no, replaced by `--load-mode` |
| `--cache-ram` / `-cram` | yes (cli, server) |
| `--ctx-checkpoints` / `-ctxcp` (also `--swa-checkpoints`) | yes (cli, server) |
| `-fit [on\|off]`, `-fitt`, `-fitc` | yes |
| `-ctk`, `-ctv` | yes |
| `llama-batched-bench`, with `-npp -ntg -npl` and `--output-format jsonl` | yes, in the tarball |
| `llama-server --no-webui`, `--cache-prompt`, `-np` | yes |
| `llama-bench -t -p -n -r -o json --no-warmup` | yes |

The x64 and arm64 Linux CPU tarballs are `llama-b12904-bin-ubuntu-x64.tar.gz` and `llama-b12904-bin-ubuntu-arm64.tar.gz`. Both unpack to `llama-b12904/` with the same binaries.

In b12904 `llama-cli` is built on the server code. Its logs show `srv` and `slot` lines, and it accepts `--cache-ram` and `--ctx-checkpoints`.

## Files

| Path | Role |
| --- | --- |
| `lab_run.py` | Entry point: `plan`, `resolve`, `run`, `collect` |
| `lab_experiments.py` | The seven experiments and the arm planner |
| `lab_common.py` | Sampler, process runner, machine facts, HTTP |
| `lab_parsers.py` | Pure parsers for help, `/proc`, `time -v`, llama-cli, llama-bench, batched-bench, server JSON |
| `lab_tables.py` | Matrix planner and markdown tables |
| `fetch.sh` | Download llama.cpp (x64 or arm64) and the model |
| `fixtures/` | Real b12904 help text and output samples used by the tests |
| `test_*.py` | Unit tests: `python3 -m unittest discover` from the repo root |

## Not covered

- GPU. Everything runs with `-ngl 0`.
- Quality. Nothing here reads a completion for correctness. Determinism compares text only.
- Several jobs at once on one runner. Each model has its own runner.
