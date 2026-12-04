# Runbook

Status as of 2026-12-02. Every command below was checked against the workflow inputs in `.github/workflows/` and the scripts in the tree on that date. All runs start by hand. Add `--ref <branch>` to run a workflow file from a branch. The workflow file must exist on that ref.

| I want to | Go to |
| --- | --- |
| Run a board | [Run a board](#run-a-board) |
| Measure the engine | [Run a lab experiment](#run-a-lab-experiment) |
| Add a model | [Add a model to the registry](#add-a-model-to-the-registry) |
| Add a task | [Add a task](#add-a-task) |
| Understand a board | [Read a board](#read-a-board) |
| Grade stored answers again | [Re-grade stored answers](#re-grade-stored-answers) |
| A run shows `infra` or incomplete | [When a run shows infra or incomplete models](#when-a-run-shows-infra-or-incomplete-models) |
| GitHub has an outage | [During a GitHub outage](#during-a-github-outage) |
| Change anything in the repo | [Rules for changing this repo](#rules-for-changing-this-repo) |

## Run a board

Workflow `v3-run.yml`. Inputs:

| Input | Values | Default |
| --- | --- | --- |
| `models` | Comma list of ids from `v3/models.json`, then `models.json` and `pool.json` (up to 40) | `qwen35-4b` |
| `tasks` | Comma list of ids from `v3/tasks/catalog.json`, or `all` | `all` |
| `samples` | Samples per task, 1 to 16. Sample 0 is temperature 0. The rest use the model's sampler | `4` |
| `protocol` | `v3-whole-fn-1` or `v3-body-only-1` | `v3-whole-fn-1` |
| `n_predict` | A number, or `model` to use each model's registry value | `model` |
| `runner` | `arm64` or `x64` for the generate jobs | `arm64` |
| `shards` | Generate jobs per model: `auto`, or 1 to 8. See [Shards](#shards) | `auto` |
| `n_cmpl` | `true` runs the n_cmpl experiment | `false` |
| `publish` | `true` commits `results/v3/<run id>/` to the branch | `false` |

A small trial, nothing committed:

```bash
gh workflow run v3-run.yml --ref main \
  -f models=qwen35-4b,gemma4-e2b -f tasks=grid_walk,ring_ops,sum_money \
  -f samples=2 -f publish=false
```

A full board for eight models on every task, committed:

```bash
gh workflow run v3-run.yml --ref main \
  -f models=deepseek-coder-6.7b,qwen35-4b,gemma4-e2b,qwen3-8b,gemma4-e4b,granite-4-2-8b,ornith-1-5-9b,qwen35-9b \
  -f tasks=all -f samples=4 -f publish=true
```

A head-to-head of two protocols is two runs with the same models and tasks and a different `protocol`:

```bash
gh workflow run v3-run.yml --ref main -f models=qwen35-9b -f tasks=all -f samples=4 -f protocol=v3-whole-fn-1
gh workflow run v3-run.yml --ref main -f models=qwen35-9b -f tasks=all -f samples=4 -f protocol=v3-body-only-1
```

Look at afterwards:

1. The `plan` job log, if it fails: it lists every problem with the inputs.
2. The generate job summary for each model: configuration, memory guard decision, wall time, requests, errors, stop reasons, tokens, cache use.
3. The `evaluate` job summary: it holds the board. See [Read a board](#read-a-board).
4. Artifacts: `cand-<model>`, or `cand-<model>-s<i>of<n>` per shard (raw replies and generation records), and `v3-results` (grades, board, evaluation manifest). They are kept for 30 days.
5. With `publish=true`, `results/v3/<run id>/`.

Run one publishing board at a time. The publish job uses the concurrency group `v3-run-push`, so two will queue, not race.

### Shards

A slow model may not get through every task before the generate deadline (280 minutes). `shards` splits one model's tasks over several generate jobs. The task ids are sorted and dealt round robin, so shard `i` of `n` does tasks `i`, `i+n`, ... and every sample of a task stays in one shard.

- `auto`: `ceil(seconds_per_attempt x tasks x samples / 8400)`, capped at 8 and at the number of tasks. 8400 s is half the deadline. `seconds_per_attempt` is an optional measured hint in `v3/models.json`; a model without it gets 1 shard. At 83 tasks and 4 samples this gives 5 for gemma4-12b, granite-4-2-8b and lfm25-24b-a2b, 3 for gemma4-26b-a4b-iq3, ornith-1-5-9b and both qwen3-coder models, 1 for gemma4-e2b and 2 for the other measured models. The hints were measured on arm64.
- A number: that many shards for every model.
- One shard is the old behaviour: same command, same artifact name, same files.

The evaluate and publish jobs run `python3 -m v3.gen.shards fold` after the download. It joins `gen/<model>/shards/s<i>/generation.json` into one `gen/<model>/generation.json` (wall time is summed, so it is runner-seconds) and lists any shard it did not find under `shards_missing`. A missing shard is never filled in: its tasks have no grades, so the model is incomplete and the board says which shard is missing.

## Run a lab experiment

Workflow `gguf-lab.yml`. The lab grades nothing and runs no model code. Inputs: `experiment`, `models`, `runner` (`x64`, `arm64` or `x64-24.04`), `hf_repo`, `hf_file`, `publish` (default true). One matrix job per model. `models` accepts ids from `models.json` or `pool.json` only. The v3 registry is not read by the lab. For a model that is only in the registry, use `bigmodel` with `hf_repo` and `hf_file`.

| Kind | Command | Look at afterwards |
| --- | --- | --- |
| probe | `gh workflow run gguf-lab.yml -f experiment=probe -f models=qwen35-9b -f runner=x64` | `probe.json` and its summary: CPU, memory, disk, flags the build offers |
| threads | `gh workflow run gguf-lab.yml -f experiment=threads -f models=qwen35-9b -f runner=x64` | The table of prompt and generation tokens per second at 1 to 4 threads |
| determinism | `gh workflow run gguf-lab.yml -f experiment=determinism -f models=qwen35-9b -f runner=x64` | Which of the three pairs (4 against 4 threads, 1 against 1, 4 against 1) give identical text |
| memory | `gh workflow run gguf-lab.yml -f experiment=memory -f models=qwen35-9b -f runner=x64` | `VmHWM`, `RssAnon`, `RssFile` per arm. Compare `default` with `load_mode_none` |
| batched | `gh workflow run gguf-lab.yml -f experiment=batched -f models=qwen35-9b -f runner=arm64` | Generation tokens per second at 1, 2 and 4 parallel sequences, and peak memory |
| server | `gh workflow run gguf-lab.yml -f experiment=server -f models=qwen35-9b -f runner=x64` | `cache_n` on the second round of prompts, and wall time against a cold start per prompt |
| bigmodel (registry or pool id) | `gh workflow run gguf-lab.yml -f experiment=bigmodel -f models=some-pool-id` | `loaded`, `any_oom`, memory arms, one `llama-bench` line |
| bigmodel (any Hugging Face file) | `gh workflow run gguf-lab.yml -f experiment=bigmodel -f hf_repo=OWNER/NAME-GGUF -f hf_file=NAME-Q4_K_M.gguf` | Same. There is no size cap. Split files (`-00001-of-0000N.gguf`) fetch every part |
| all-light | `gh workflow run gguf-lab.yml -f experiment=all-light -f models=qwen35-9b,qwen3-8b -f runner=arm64` | Runs probe, threads, determinism and memory in one go |

Add `-f publish=false` to keep results in the run artifact only. With publish on, `results/lab/<run id>/<model id>/` gets `<experiment>.json`, `SUMMARY.md` and `raw/`.

An arm that ran out of memory is a result, not a failure: the job stays green and the arm shows `oom: true`. Read the JSON. A job that ran green does not mean the model loaded.

## Add a model to the registry

1. **Find the file** on Hugging Face. v3 rows hold one file. Pick the repo and the exact file name.
2. **Get the revision and sha256 from the response headers.** The download URL answers a redirect that carries them:

   ```bash
   curl -sI "https://huggingface.co/OWNER/REPO/resolve/main/FILE.gguf" \
     | grep -i '^x-repo-commit\|^x-linked-etag\|^x-linked-size'
   ```

   | Header | Goes into | Note |
   | --- | --- | --- |
   | `x-repo-commit` | `revision` | The commit hash of the repo now |
   | `x-linked-etag` | `sha256` | Remove the quotes |
   | `x-linked-size` | `size_bytes` | Bytes |

3. **Load-test it with the lab first.** The lab cannot read the registry, so give it the repo and file:

   ```bash
   gh workflow run gguf-lab.yml -f experiment=bigmodel -f runner=x64 \
     -f hf_repo=OWNER/REPO -f hf_file=FILE.gguf
   ```

   Read `loaded` and `any_oom`, and the peak memory of the `load_mode_none` arm. The generator uses `--load-mode none`, so that is the number that counts. Repeat with `-f runner=arm64` if generation will run there. A file that loads but peaks above about 13 GiB leaves little room for slots.
4. **Choose settings.** Start from the defaults and add only what the model needs.

   | Setting | How to choose |
   | --- | --- |
   | `sampler` | Use the vendor's advice for non-thinking use if there is one. If there is none, leave the default and say so in `note` |
   | `reasoning` | Does the chat template think by default? If a template switch exists, `template_kwarg` (`enable_thinking: false`). If the model always thinks, `effort` with a low value, plus `reasoning_budget` and a larger `n_predict`. See [MODELS.md](MODELS.md) |
   | `prompt_path` | `prefill` for most models. `chat` for harmony-style models that cannot take a prefill |
   | `extra_stop` | The model's own end markers, from its template |
   | `slots`, `slot_ctx` | 4 and 4096 unless memory is tight. Large models start at 2 slots |
   | `memory` | Set `overhead_gib` to the lab peak minus the file size. The per-slot cost is a guess until a lab memory run at the real slot count |
   | `n_predict` | 1024 by default. Larger for models that think |
   | `note` | The source of the numbers: lab run ids, vendor advice, anything unmeasured |

5. **Add the row** to `v3/models.json` (keep the id short, lowercase, with no spaces). Set `params_active_b` for mixture-of-experts models.
6. **Check it offline.** `python3 -m unittest discover` from the repo root loads and validates the registry. A dry run writes the requests without generating:

   ```bash
   python3 -m v3.gen.generate --model MODEL_ID --out /tmp/dry --dry-run
   ```

7. **Run a small board** on one task with `samples=1` and read the generate job summary: memory guard, errors, stop reasons. Then run a full board.
8. Merge only after the checks in [Rules for changing this repo](#rules-for-changing-this-repo).

## Add a task

The long guide is in [../v3/taskkit/README.md](../v3/taskkit/README.md) and [TASKS.md](TASKS.md). The steps:

1. **Author brief.** One skill per task. State the rules in plain words. Decide what the wrong versions will be before you write the reference.
2. **Write the files** in `v3/tasks/<id>/`: `task.json`, `reference.rs`, `prompt.md`, `driver.rs`, and at least 6 files in `wrong/`.
3. **Admission.** Locally, with cargo installed:

   ```bash
   python3 v3/taskkit/admit.py <id> --report /tmp/admit.json
   ```

   Then on a real runner, because the sandbox and the toolchain there are the ones that count:

   ```bash
   gh workflow run v3-admit.yml --ref <branch>
   ```

   The workflow also starts on any push that touches `v3/tasks/**` or `v3/taskkit/**`. It checks the catalog is current, runs the task kit tests, and admits every task. Read the summary table: every task must show admitted.
4. **Second reader.** A different person or agent that has not seen `reference.rs` or the `wrong/` files reads only `prompt.md` and the signature, and writes a solution. Run it through the checker. Any disagreement means the prose is unclear: fix the sentence, not the reference, unless the reference is wrong. Record what changed in the commit message.
5. **Rebuild the catalog:**

   ```bash
   python3 v3/taskkit/build_catalog.py
   ```

   `--check` tells you if it is current. The suite hash changes, so boards before and after are not directly comparable.
6. Merge only after the checks in [Rules for changing this repo](#rules-for-changing-this-repo).

## Read a board

The board is `board.md` (also in the `evaluate` job summary) and `board.json`. Top to bottom:

| Section | What to read |
| --- | --- |
| Header | Run id, commit, suite hash (it must match `v3/tasks/catalog.json`), evaluator hash, hidden seed, llama.cpp build, GGUF sha256, architecture and CPU per model |
| Ranking | pass@1, pass@k and mean pass rate, each with the count and a Wilson 95% interval. Order is pass@K, then pass@1, then mean pass rate |
| "vs next" | Exact McNemar test against the next row. "not separable" means p above 0.05. Do not read an order between two rows that are not separable |
| Configuration | Model, protocol, request path and sampler. One model can run in several configurations |
| Cost | Tasks solved per generation hour, tokens per solved task, tokens per second, share of replies that hit the token cap |
| Model by task | Samples passed over samples run |
| What each model adds | Tasks one model solves that another does not. The greedy order shows which models to keep |
| Incomplete models | Missing or invalid grades, `infra` grades, or generation errors. Never ranked |

To compare two models by hand on stored grades:

```bash
python3 -m v3.board.build_board compare --grades eval-out/grades \
  --expected eval-out/expected.json --a MODEL_A --b MODEL_B --k 2
```

For a published run the same files are under `results/v3/<run id>/` (`grades/`, `expected.json`).

## Re-grade stored answers

Use this when the evaluator or a task changed and you want old replies graded by the new code. Re-grading never changes the old grades: `run_eval` refuses an `--out` whose `grades/` already exists.

**v3 replies** (published candidates):

```bash
python3 -m v3.eval.run_eval --candidates results/v3/<run id>/candidates --tasks v3/tasks \
  --out /tmp/regrade --sandbox docker --seed <seed from results/v3/<run id>/evaluation.json> --jobs 4
python3 -m v3.eval.complete --expected results/v3/<run id>/expected.json --grades /tmp/regrade/grades \
  --tasks v3/tasks --evaluator-hash <hash from /tmp/regrade/evaluation.json>
```

Use the same seed to compare with the old grades, or a fresh seed to test for overfitting to one seed.

**Baseline replies** (the old Rust transcripts under `results/`): convert them to candidate records first. The old verdicts are not carried over.

```bash
python3 v3/eval/tools/import_old_results.py --results results --out /tmp/old-candidates
python3 -m v3.eval.run_eval --candidates /tmp/old-candidates --tasks v3/tasks \
  --out /tmp/old-regrade --sandbox docker --seed 1
```

Only tasks that exist in `v3/tasks` get graded. There is no workflow for re-grading. It needs Docker on the machine. `--sandbox local` exists for development only and is not a security boundary. Do not publish grades made with `--keep-hidden-failures`.

## When a run shows infra or incomplete models

`infra` means trusted code or the machine failed. It is never the model's fault. A model with any `infra` grade, a missing grade, or a generation error is **incomplete** and is not ranked. This is on purpose.

1. Open the `evaluate` job log and the `completeness.json` in the `v3-results` artifact. Each incomplete model has reasons such as `infra <model>/<task>/<sample>: <detail>`.
2. Look at the `detail` of the infra grade. Typical causes: a Docker image pull failed, a judge build failed, the machine ran out of disk or memory.
3. If the cause was the machine, run the same inputs again. The seed will differ, so compare per-model results, not exact numbers.
4. If the cause is a judge build failing on one task, run `python3 v3/taskkit/admit.py <task>`. A task that does not admit is a bug in the task.
5. A generate job that died leaves no artifact or a partial one. Check the generate summary: errors count, `server_error`, and the stop reasons. A model whose server never started needs a memory look: see the memory guard line.
6. Never rank an incomplete model by hand. Re-run it alone (`-f models=<id>`) and compare with the others by the McNemar test, not by eyeballing.

## During a GitHub outage

Status as of 2026-12-02: on that day a major Actions outage ran from about 16:26 UTC. It cost one baseline run half of its result files, and one push did not start CI. Both were fixed by running again by hand. Nothing else was affected.

During an outage:

- A push may not trigger CI. Start the workflows by hand: `gh workflow run v3-selftest.yml --ref <branch>` and `gh workflow run v3-admit.yml --ref <branch>`. Do not merge on the strength of a missing red.
- Artifacts may be missing or half uploaded. The publish job downloads `cand-*` with `continue-on-error`, so a publish can succeed with fewer files. Check `expected.json` and `completeness.json` in the published directory. Any model with missing cells shows as incomplete.
- A publish that fails to push tries 5 times with rebase, then fails. The artifact `v3-results` is still on the run for 30 days (14 days for the lab). Re-run the failed job from the Actions page, or start the run again.
- Do not trust a run that finished during the outage until you have checked its file counts against `expected.json`.

## How results are published

| What | Where | Who writes it |
| --- | --- | --- |
| v3 board and grades | `results/v3/<run id>/` | The `publish` job of `v3-run.yml`, only when `publish=true`. Only the `contents: write` job can commit |
| The attempt log | `results/v3/log/attempts-<run id>.jsonl` | The same `publish` job, from 2026-12-03. `v3-set-run.yml` writes its own rows from the rounds |
| Lab results | `results/lab/<run id>/<model id>/` | The publish job of `gguf-lab.yml`, when `publish` is on (the default) |
| Baseline boards | `results/latest`, `results/rust/latest`, `results/rung2/latest`, `results/harness/`, `results/runs/` | The old workflows. Frozen |

Publishing copies a fixed list of files and skips links, odd names and files over 2.5 MB. `results/v3/<run id>/` holds `candidates/`, `gen/`, `grades/`, `evaluation.json`, `completeness.json`, `expected.json`, `board.json`, `board.md` and `manifest.json`. Hidden failing inputs are not in the grades. Do not delete published result directories: they are the dataset.

## Bring in a run published on another account

A run dispatched on one account commits its board to that account's repository.
To bring it here (both repositories are public, so no token is needed):

```bash
git remote add old https://github.com/<owner>/gguf-runner-smoke.git
git fetch old main --depth=3
git checkout old/main -- results/v3/<run id>
python3 -m v3.rounds.log backfill --run-dir results/v3/<run id>
```

The backfill writes `results/v3/log/attempts-<run id>.jsonl` from the published
folder. Nothing is regraded. Say in the commit message which repository and commit
it came from, because the run id alone no longer says where it ran.

## Measure how many jobs this account runs at once

Do this before sizing a wide run, and whenever a round seems to be queueing more
than it should. Documented limits have not matched measurement here; see
[notes/concurrency-2026-12-03.md](notes/concurrency-2026-12-03.md).

```bash
# Start it against an empty queue, or it measures the queue, not the limit.
gh workflow run concurrency-probe.yml --ref main -f runner=x64 -f jobs=24 -f seconds=120
python3 scripts/peak_concurrency.py <run id> --prefix probe

# What a past run actually achieved, here or in any public repository:
python3 scripts/peak_concurrency.py <run id> [--repo OWNER/NAME] --prefix generate
```

A round that saturates the account makes every other job queue behind it, `ci` and
`v3-admit` included. Check for an empty queue before starting one, and expect no CI
feedback until it drains.

## Rules for changing this repo

These apply to everyone, and to every agent.

1. **Work on a branch.** Do not commit to `main` directly. Do not push from a worker branch without review.
2. **Tests green.** All of these must pass:

   | Command | Covers |
   | --- | --- |
   | `python3 -m unittest discover` (repo root) | `lab/`, `v3/board`, `v3/eval`, `v3/gen` |
   | `python3 -m unittest discover -s v3/taskkit -p 'test_*.py'` | The task kit |
   | `python3 -m unittest discover -s v3/realwork -p 'test_*.py'` | The mutant-killer tools |
   | `python3 -m unittest discover -s scripts -p 'test_*.py'` | The frozen baseline scripts (the `ci.yml` workflow also runs each file directly) |
3. **The self-test and admission must pass on a real runner before merge.** Run `v3-selftest.yml` and `v3-admit.yml` on the branch and read them. Local green is not enough, because the Docker containment test and the toolchain only exist there.
4. **Documentation changes** do not need a runner, but they must not change code, workflows or tasks.
5. **Do not touch the parked files:** `.github/workflows/gguf-split.yml`, `split.json`, `scripts/split_*`, `scripts/tailscale_up.sh`, `scripts/rpc_gate.py`.
6. **Do not change the frozen baseline.** New work goes under `v3/`.
7. **A change to `v3/eval`, `v3/schema`, `v3/taskkit` or any task changes a hash.** Old grades will no longer match the new evaluator hash or task hash, and the completeness check will say so. That is correct. Re-grade or re-run.
8. **Python is standard library only**, Python 3.10 or newer. Shell scripts use `set -euo pipefail`. Rust in tasks is standard library only and builds with `--offline`.
9. **Public repo.** Nothing private, no secrets, no names of people. Plain words, short sentences, no em dashes.
10. **Never make a ranking claim without counts, an interval and a paired test.**

## The frozen baseline

The old workflows still run if you start them, and their old runbook is kept in [ARCHITECTURE.md](ARCHITECTURE.md) under "The frozen baseline" and in [LOOP.md](LOOP.md), [SUITES.md](SUITES.md), [SCORING.md](SCORING.md) and [METRICS.md](METRICS.md). Short version: `gguf-arena.yml` takes `wave` (`light`, `rest`, `all`, `probe`), `suite` (`python`, `rust`, `rung2`), `vote`, `publish` and `models`. `gguf-harness.yml` takes `protocol`, `models`, `publish` and `chain`. `gguf-bench.yml` and `gguf-smoke.yml` take `wave`. `gguf-search.yml` is frozen and stops unless `override_freeze` is true. `gguf-split.yml` is parked. Do not start it.
