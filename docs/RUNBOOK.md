# Runbook

## Run a ranking

1. The repo must stay **public**. A private repo's standard runner is 8 GB and the larger GGUFs will not load. Do not switch this repo to private to "clean up" the results.
2. Actions → **gguf-arena** → Run workflow.
3. Branch: `main`. Wave: `all` for the eight-model board, `light` or `rest` for a cheaper check.
4. Leave **vote** off. Leave **publish** on.
5. One `all` run is eight jobs, at most three at once. Expect roughly 5 to 20 minutes per model depending on file size. Public standard runners are free for a public repository. A vote doubles that, because each model is downloaded again.

The run is green when **rank** is green. A red generate cell means that model never produced grades (download, disk, or a crash in the grader), not that it failed the tests. Open the cell log. The tail prints one line of JSON per task.

## Read the result

- The rank job summary is the table.
- After publish, [`results/latest/leaderboard.md`](../results/latest/leaderboard.md) and `leaderboard.json` are on `main`.
- `results/latest/<model>/<task>.py` is the code that was executed. `<task>.txt` is the raw transcript.
- A tie is a real result. Do not re-rank by the `gen sec` column.

If publish fails on the push, the leaderboard artifact is still on the run for 14 days. The usual cause is branch protection on `main`. This repo does not use it. Nothing in the generate job can push.

Run one arena at a time. Two publishes can race on `results/latest`.

## Run a vote

Dispatch again with **vote** on. You do not have to, and you should not, treat `votes.md` as the ranking.

Voters see a truncated copy of each answer (500 characters), not the tests, and not the letter key. A ballot that does not fit in context 2048 is the model's problem; the tests already graded the full function. The tally lists self-votes. Some are expected. They are not removed.

## Add a task

1. Add `tasks/prompts/<id>.txt`. Describe the function. Do not include the tests, and do not include a `def` line or the models' echoed prompt can be mistaken for the answer.
2. Add `tasks/tests/<id>.py` in the same style as the others. Read the solution from `SOLUTION_PATH`.
3. Add `tasks/reference/<id>.py`, a solution that passes.
4. Add an object to `tasks/catalog.json` with `id`, `entry`, and a one-line `blurb`. The blurb is what voters see. It must match the tests.
5. From a clone:

```bash
python3 scripts/selftest_grader.py
```

That grades every reference, a couple of known-bad answers, the tie policy, and the ballot blinding. It does not download a model. If it fails, do not dispatch the arena.

New tasks change what "best" means. The leaderboard records a short hash of the catalog and the tests as `suite`, so two runs are comparable only when that hash matches.

## Add a model

Add one object to `models.json`:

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

`id` is the job name. `wave` is `light` or `rest`. `repo` and `file` are the Hugging Face path. Both workflows read this file. There is no second list to edit.

Confirm the file exists before a full wave. A `rest` dispatch of one new id is the cheap check: temporarily set its wave, run rest, then put it where you want it. Or run smoke on `all` first if you only care that it loads.

## Fit smoke

Actions → **gguf-smoke**. Use this after changing `prepare_runner.sh`'s llama.cpp pin or a filename. Smoke does not publish a leaderboard. The arena and the smoke download the binary separately on purpose, so a ranking run does not depend on the smoke script.

## Failure notes

| Symptom | What it usually is |
| --- | --- |
| `Unrecognized named-value: matrix` | A job-level `if` mentioned `matrix`. Keep the filter in the plan job. |
| `failed to parse workflow` | YAML or an expression error. The run never starts. |
| curl exit 22 on the GGUF | Filename or repo in `models.json` does not match Hugging Face. |
| `no-code` on a task | The model never wrote `def <entry>`. Often it spent the 512 tokens on prose. That is a failed task, not a broken runner. |
| `timeout` on a task | The function ran longer than 20 seconds, or llama.cpp hit the 8 minute cap. |
| rank red, "No grade files" | Every generate job failed before grading. Read those logs. |
| Node 20 deprecation warning | `actions/checkout` and `actions/upload-artifact` at v4. It is a warning. The steps still run. |

Disk on the current public image is large. The cleanup of preinstalled SDKs in `prepare_runner.sh` is still there so a smaller image does not fill up mid-download. Weights stay on the runner and are deleted with it.
