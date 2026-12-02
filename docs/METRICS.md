> **Frozen baseline.** This page describes the frozen baseline (the old per-task metrics rows). It is kept as written so old results stay readable, and it is not updated. The current design is in [FINDINGS.md](FINDINGS.md) for measured facts and [ARCHITECTURE.md](ARCHITECTURE.md) for what the v3 board reports.
> Status as of 2026-12-02.

# Metrics

Every graded task writes these fields into `grade.json`. `results/<run>/metrics.jsonl` is one row per model per task, which is the file to load for a paper. The markdown board is only a glance.

Speed never changes the rank. A quality tie stays a tie.

## Why generation time was n/a

GNU time prints:

```text
Elapsed (wall clock) time (h:mm:ss or m:ss): 0:07.69
```

The old parser used a greedy `.*:`, so the colon inside `0:07.69` was eaten and only `07.69` remained. A single number was rejected. RSS had no extra colon, so it still parsed. `scripts/metrics.py` now anchors on the label and reads minutes and seconds. `scripts/test_metrics.py` locks that case.

Run `46747707885` was already executing the old parser. Its raw `time.txt` files still have the clock line. `scripts/regrade_metrics.py` fills `elapsed_sec` from those files without re-running the models. That run is protocol `arena-v1`: rates from the footer, no token counts.

## What is measured

| Field | Source | Meaning |
| --- | --- | --- |
| `elapsed_sec` | GNU time | Wall clock for that task, **including a cold model load** |
| `user_sec`, `sys_sec`, `cpu_pct` | GNU time | CPU time and busy percent |
| `rss_kib` | GNU time | Peak resident set for that process |
| `major_faults`, `minor_faults` | GNU time | Page faults |
| `fs_in`, `fs_out` | GNU time | Filesystem reads and writes |
| `exit_status` | GNU time | llama.cpp's exit code |
| `prompt_tps`, `gen_tps` | llama footer, or `--perf` if present | Prompt-eval and decode tokens per second |
| `load_ms`, `prompt_ms`, `prompt_tokens` | `--perf` only | Prefill. Null on arena-v1 |
| `eval_ms`, `eval_tokens` | `--perf` only | Decode. Null on arena-v1 |
| `total_ms`, `total_tokens` | `--perf` only | Prefill plus decode |
| `hit_cap` | `eval_tokens >= 512` | The 512-token cap was reached. Null when tokens were not recorded |
| `completion_chars`, `solution_chars`, `solution_lines` | the transcript | Size, not quality |
| `llama_build` | the banner | The llama.cpp build string |
| `tests_*`, `passed`, `error` | the hidden tests | The only ranking inputs |

`machine.json` on each model records `nproc`, `mem_kib` and the CPU name. `protocol.json` records context 2048, 512 predict tokens, temperature 0, seed 1, threads, and `cold_start_per_task: true`.

Do not invent token counts from a tokens-per-second footer. Those counts stay null until the perf block is actually in the log. `--perf` turns the block on, but llama.cpp b12904 prints it at info level and the default log threshold is error, so run `46754489835` still has null token counts. Arena runs after the threshold change pass `-lv 3` and `--log-file`, and those lines are what fill `prompt_tokens` and `eval_tokens`. The protocol name stays `arena-v2`.

## Two different clocks

Wall seconds make a small model look slow if the weights take most of the time to load, because every task starts llama.cpp again. Decode tokens per second is the fair speed comparison across tasks of different lengths. Prompt tokens per second is how fast the model reads the spec. Report both. Do not add them into one score.

`llama-bench` (`gguf-bench.yml`) is a third clock: fixed pp512 and tg128, three repetitions, no task and no correctness. It answers "how fast is the matrix math" and nothing else. Raw JSON is kept under `results/bench/<run-id>/`.

## What is kept

| Path | What |
| --- | --- |
| `results/latest/` | Latest Python board. Overwritten on purpose. |
| `results/rust/latest/` | Latest Rust board. Does not replace the Python board. |
| `results/runs/<run-id>/` | A copy of that run's board, grades, transcripts, `time.txt`. Not deleted. |
| `results/bench/<run-id>/` | llama-bench JSON |
| `results/search/<run-id>/` | One challenger, and `decision.json` |

GitHub artifact retention is 14 days. The git history is the archive.
