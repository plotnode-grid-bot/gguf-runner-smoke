# Runbook

## Run a ranking

1. The repo must stay **public**. A private repo's standard runner is 8 GB and the larger GGUFs will not load. Do not switch this repo to private to "clean up" the results.
2. Actions → **gguf-arena** → Run workflow.
3. Branch: `main`. Wave: `all` for the eight-model board, `light` or `rest` for a cheaper check. Suite: `python` unless you mean the Rust suite.
4. Leave **vote** off. Leave **publish** on.
5. One `all` run is eight jobs, up to eight at once. Expect roughly 5 to 20 minutes per model depending on file size. Public standard runners are free for a public repository. A vote doubles that, because each model is downloaded again. Vote is ignored on the Rust suite.

The run is green when **rank** is green. A red generate cell means that model never produced grades (download, disk, or a crash in the grader), not that it failed the tests. Open the cell log. The tail prints one line of JSON per task.

## Read the result

- The rank job summary is the table.
- After publish, Python is [`results/latest/leaderboard.md`](../results/latest/leaderboard.md). Rust is `results/rust/latest/`. The same files are copied to `results/runs/<run-id>/` and are not overwritten later.
- `metrics.jsonl` next to the board is one row per model per task.
- A tie is a real result. Do not re-rank by the wall-seconds column or by tokens per second.

If publish fails on the push, the leaderboard artifact is still on the run for 14 days. The usual cause is branch protection on `main`. This repo does not use it. Nothing in the generate job can push.

Run one arena at a time. Two publishes can race on `results/latest`.

## Generation time

Wall seconds come from GNU time. The label is `Elapsed (wall clock) time (h:mm:ss or m:ss): 0:07.69`. An older parser treated the colon inside the time as the end of the match and stored nothing, while RSS still showed up. That is fixed in `scripts/metrics.py`.

Those wall seconds include a cold load of the GGUF on every task. The `gen t/s` column is decode speed and does not include the load. Token counts exist only when llama.cpp was started with `--perf` (protocol `arena-v2`). The eight-model run that was in flight when the parser was fixed is `arena-v1`: regrade it from the artifacts, do not pretend the tokens were counted.

```bash
python3 scripts/regrade_metrics.py collected arena-v1
python3 scripts/rank.py collected /tmp/board --wave all --suite python
```

## Run a vote

Dispatch again with **vote** on and suite `python`. You should not treat `votes.md` as the ranking.

Voters see a truncated copy of each answer (500 characters), not the tests, and not the letter key. A ballot that does not fit in context 2048 is the model's problem; the tests already graded the full function. The tally lists self-votes. Some are expected. They are not removed.

## Bench

Actions → **gguf-bench**. This is llama-bench at pp512 and tg128, three reps, GPU layers 0. It does not grade code. Output is `results/bench/<run-id>/<model>.json`.

## Search

`pool.json` is the allow-list. The workflow will not download a GGUF that is not listed there or on the roster. Actions → **gguf-search** with the challenger left empty walks that list one model at a time. The policy and the budget cap are in [LOOP.md](LOOP.md). A win replaces the weakest row and splices that one model into the suite board. It does not re-run the other seven.

A model that needs more than one 16 GB runner is not in the pool. That experiment waits on a harder suite. See LOOP.md.

## Add a task

1. Add `tasks/prompts/<id>.txt` (or `tasks/rust/prompts/<id>.txt`, or `tasks/rung2/prompts/<id>.txt`). Describe the function. Do not include the tests, and do not include a `def` or `fn` line or the echoed prompt can be mistaken for the answer.
2. Add the hidden test. Python tests read `SOLUTION_PATH`. Rust tests are `cargo` tests against crate `sol`.
3. Add a reference solution that passes.
4. Add an object to the catalog with `id`, `entry`, and a one-line `blurb`.
5. From a clone:

```bash
python3 scripts/test_metrics.py
python3 scripts/test_roster.py
python3 scripts/test_campaign.py
python3 scripts/test_rust_refs.py
```

New tasks change what "best" means. The leaderboard records a hash of the suite as `suite`, so two runs are comparable only when that hash matches. Python and Rust hashes are not comparable to each other.

## Add a model

Add one object to `models.json` to put it on the roster, or to `pool.json` to put it on the allow-list. Pool order is the order search tries them. A file over 8 GiB is refused on a single runner.

```json
{
  "id": "short-name",
  "wave": "rest",
  "family": "family",
  "license": "Apache-2.0",
  "repo": "org/repo",
  "file": "exact-filename-Q4_K_M.gguf"
}
```

`id` is the job name. `wave` is `light` or `rest`. `repo` and `file` are the Hugging Face path. There is no second list inside the workflow.

Confirm the file exists before a full wave. A `rest` dispatch of one new id is the cheap check: temporarily set its wave, run rest, then put it where you want it. Or run smoke on that id first if you only care that it loads.

## Fit smoke

Actions → **gguf-smoke**. Use this after changing `prepare_runner.sh`'s llama.cpp pin or a filename. Smoke does not publish a leaderboard. The arena and the smoke download the binary separately on purpose, so a ranking run does not depend on the smoke script.

## Failure notes

| Symptom | What it usually is |
| --- | --- |
| `Unrecognized named-value: matrix` | A job-level `if` mentioned `matrix`. Keep the filter in the plan job. |
| `failed to parse workflow` | YAML or an expression error. The run never starts. |
| curl exit 22 on the GGUF | Filename or repo in `models.json` does not match Hugging Face. |
| `no-code` on a task | The model never wrote the function. Often it spent the 512 tokens on prose. That is a failed task, not a broken runner. |
| `compile` on a Rust task | The file did not compile. A failed task, not a broken runner. |
| `timeout` on a task | The function ran too long, cargo hung, or llama.cpp hit the 8 minute cap. |
| rank red, "No grade files" | Every generate job failed before grading. Read those logs. |
| Node 20 deprecation warning | `actions/checkout` and `actions/upload-artifact` at v4. It is a warning. The steps still run. |
| search says suite hash differs | The baseline board was scored with different tests than this checkout. |

Disk on the current public image is large. The cleanup of preinstalled SDKs in `prepare_runner.sh` is still there so a smaller image does not fill up mid-download. Weights stay on the runner and are deleted with it.
