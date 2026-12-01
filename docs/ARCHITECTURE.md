# Architecture

One model per job. The runners cannot hold two of the larger GGUFs at once, and a shared disk cache would not survive the job anyway. Each job downloads llama.cpp and its own file, generates, grades, and uploads a small artifact. The GGUF is not uploaded.

## Jobs

`gguf-arena.yml` is `workflow_dispatch` only. Pushing the leaderboard cannot start another run.

| Job | Runs when | Reads | Writes |
| --- | --- | --- | --- |
| plan | always | `models.json` | JSON list of model ids |
| generate | one matrix cell per id, max 3 at a time | prompts, `tasks/prompts` | artifact `arena-<id>` |
| rank | after generate, even if some models failed | those artifacts | artifact `leaderboard` |
| ballots | only if vote is on | artifacts plus `tasks/catalog.json` | `ballots` and `ballot-key` |
| vote | only if vote is on | ballots, not the key | artifact `vote-<id>` |
| tally | only if vote is on | key plus vote artifacts | artifact `vote-report` |
| publish | rank succeeded, and tally succeeded or was skipped | those artifacts | commit on `main` under `results/latest` |

`plan` has to exist. A job-level `if` cannot see `matrix`, so the wave is turned into a JSON array before the matrix starts. Smoke uses the same pattern.

Generate exits 0 when the model answered and the grader ran, including when the tests failed. It exits non-zero when the download or the grader itself breaks. `fail-fast` is off, so one bad model does not cancel the others. Rank still runs if the workflow was not cancelled.

## Files

| Path | Role |
| --- | --- |
| `models.json` | id, wave, Hugging Face repo, GGUF filename, license |
| `scripts/prepare_runner.sh` | free disk, download llama.cpp b12904, download one GGUF |
| `scripts/arena.sh` | loop the catalog, `llama-cli`, then grade |
| `scripts/grade_task.py` | extract code, run hidden tests, write `grade.json` |
| `scripts/rank.py` | leaderboard JSON and markdown |
| `scripts/build_ballots.py` | anonymize answers |
| `scripts/vote.sh` | second generation pass, 32 tokens, one letter |
| `scripts/tally.py` | majority, ties, self-vote count |
| `tasks/catalog.json` | task id, entry function, one-line spec used on the ballot |
| `tasks/prompts/` | what the model sees. No tests in here |
| `tasks/tests/` | hidden tests. Loaded with `SOLUTION_PATH` |
| `tasks/reference/` | known-good answers, used only by the selftest |
| `prompts/system-arena.txt` | "one python block" |
| `prompts/system-vote.txt` | "BEST X" |
| `results/latest/` | published board and the code that was graded |

`llama-cli` flags, same as the fit smoke except temperature and seed: `-ngl 0`, context 2048, 512 new tokens, `--temp 0`, `--seed 1`, `--reasoning off`, `--single-turn`, `--simple-io`. Reasoning is off so a thinking model does not spend the token budget before it writes code.

## Artifacts

Artifacts last 14 days. The commit on `main` is the copy that stays. Publish is a separate job so a generate job never has a token that can push, and so model code runs without `contents: write`.

## Smoke

`gguf-smoke.yml` is the older fit check: one Rust off-by-one, no leaderboard. It does not call the arena scripts. Keep it for "did the runner and the file URL break?" Do not read `fixed: true` there as a quality ranking. The Gemma E2B closed-form answer is the example in [SCORING.md](SCORING.md).
