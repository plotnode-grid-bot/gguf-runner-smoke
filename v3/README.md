# v3: propose, then prove

A small model proposes a Rust function. A compiler and hidden tests decide if it is right. No model output is ever trusted. The old pipeline (`scripts/arena.sh`, `scripts/harness.sh`) stays as it is, as a frozen baseline.

## Parts

| Dir | What it does |
| --- | --- |
| `tasks/` | One directory per task: prompt, signature, reference, driver, wrong solutions. `catalog.json` lists them with hashes. |
| `taskkit/` | Builds the runner (candidate side) and the judge (reference side) for a task. |
| `gen/` | Generation: prompts, one `llama-server` per model, raw candidate records. |
| `models.json` | The v3 model registry: files, pins, sizes, parameters and per-model settings. |
| `eval/` | The trusted evaluator. It compiles and runs candidates in sandboxes and writes every grade. |
| `schema/` | The candidate and grade record shapes. |
| `board/` | Turns grades into the results board. |
| `configs/`, `rounds/`, `sets/` | Configurations, rounds of a set-run, the outcome log, and the set builder (below). |
| `realwork/` | Real-work jobs on a public Rust target. The mutant-killer job (`.github/workflows/v3-mutants.yml`): a model writes one test per surviving mutant, a trusted evaluator decides. See `realwork/README.md`. |

## The workflow: `.github/workflows/v3-run.yml`

Start it by hand. It has a plan job, three main jobs, and an optional publish job.

1. **plan** checks the inputs against `models.json`, `pool.json` and `tasks/catalog.json`. It picks the hidden seed for the hidden test cases from the run id, the run attempt and 16 random bytes. The seed goes only to the evaluate job, and it is published with the results afterwards.
2. **generate** runs once per model, up to 10 at a time, on the runner the `runner` input picks: `arm64` (default, `ubuntu-24.04-arm`) or `x64` (`ubuntu-26.04`). It downloads llama.cpp and the model (`scripts/prepare_runner.sh`), starts one `llama-server`, and asks for every task and sample. It uploads the raw replies as artifact `cand-<model>`. With the `shards` input a model's tasks are split over several such jobs (sorted task ids dealt round robin); each uploads `cand-<model>-s<i>of<n>` and `v3/gen/shards.py fold` joins them before grading (see `docs/RUNBOOK.md`). It can read the repo and nothing else. It never compiles or runs model code, and it never grades.
3. **evaluate** has no permissions and no secrets. It downloads all candidate artifacts as data, then runs `eval/run_eval.py` in Docker sandboxes with the hidden seed, then `eval/complete.py` to find models with missing or broken grades, then builds the board. It uploads everything as artifact `v3-results` and writes the board to the job summary.
4. **publish** runs only when `publish` is true. It is the only job that can write. It copies a fixed set of files into `results/v3/<run id>/` and commits them to the branch the workflow ran on.

### Who is trusted with what

| Job | Can write to the repo | Sees the hidden seed | Runs model code |
| --- | --- | --- | --- |
| plan | no | makes it | no |
| generate | no | no | no |
| evaluate | no | yes | yes, only inside sandboxes with no network |
| publish | yes | after the fact (it is in the results) | no |

Grades never contain hidden failing inputs (the evaluator drops them unless told otherwise, and the workflow never tells it otherwise).

### Run it

```
gh workflow run v3-run.yml --ref <branch> \
  -f models=qwen35-4b,gemma4-e2b -f tasks=grid_walk,ring_ops,sum_money \
  -f samples=2 -f protocol=v3-whole-fn-1 -f n_predict=1024 -f publish=false
```

`tasks=all` runs every task in the catalog. With `publish=true` the results land in `results/v3/<run id>/`. `n_predict=model` (the default) uses each model's registry value. `-f runner=x64` runs generation on x64. `-f n_cmpl=true` turns on the n_cmpl experiment.

## Runners and architectures

arm64 hosted runners batch far better than x64 (a 9B model goes from 5.76 to 14.95 generated tokens per second with 4 sequences; x64 from 3.75 to 7.0), and they are the same CPU every time. `scripts/prepare_runner.sh` picks the llama.cpp tarball for `uname -m` from `pins.json` (`llama_cpp_by_arch`; the old `llama_cpp` entry is the x64 one and the old workflows still use it). The architecture is recorded in `generation.json` and shown on the board. Evaluate and publish stay on x64, because the sandbox images are x64.

## The model registry (`models.json`)

`v3/models.json` is separate from the frozen `models.json` and `pool.json`. The plan job accepts ids from the registry first, then from the old files (those get the registry defaults). Each row has the repo, file, commit, sha256, size, licence, family, and total and active parameters. `settings` (laid over `defaults`) holds:

| Setting | Meaning |
| --- | --- |
| `reasoning` | How thinking is switched off: `template_kwarg` (`enable_thinking: false`), `server_flag` (`--reasoning off`), `effort` (a per-request `reasoning_effort`, for models that always reason), `system_line` (a line added to the system prompt), or `none`. Every mode but `effort` also passes `--reasoning off`. |
| `reasoning_budget` | `--reasoning-budget` value, or null to leave it out. |
| `sampler` | temperature, top_p, top_k, min_p for samples 1 and up (vendor advice where there is any). Sample 0 is always temperature 0. Repetition, presence, frequency and DRY penalties are always off. |
| `extra_stop` | The model's own end markers. |
| `slots`, `slot_ctx` | Server slots and context per slot. |
| `n_predict` | Token cap. |
| `jinja` | Pass `--jinja`. |
| `prompt_path` | `prefill`, `plain`, `chat` or `raw` (below). |
| `memory` | Overhead and per-slot context cost for the memory guard. |

## Request paths

| Path | How | Stop rule | `raw_completion` |
| --- | --- | --- | --- |
| `prefill` (default) | `/apply-template`, then "```rust" and a newline appended, then `/completion` with tokens | "\n```" plus end markers | prefill + reply + closing fence |
| `plain` | `/apply-template` without the prefill | "\n```\n" plus end markers (cannot match "```rust") | reply + closing fence |
| `chat` | `/v1/chat/completions`. For harmony models (gpt-oss), where a prefill is not possible | only the model's own end markers, because stops also act on the reasoning text | the final answer; the reasoning goes to `reasoning_text` |
| `raw` | no chat template: system and user text, then the prefill | as `prefill` | as `prefill` |

A `prefill` request switches to `chat` when the rendered template is harmony, and to `raw` when `/apply-template` fails. The path used and any fallback are recorded in each record under `generation`. `--dry-run` writes every request for one model, or for every registry model with `--model all`, without generating; with `--server-url` it also renders the template through that server.

## Memory guard

Before the server starts, the generator estimates peak memory as file size + overhead (0.5 GiB) + slots x (per-slot context / 2048) x 0.05 GiB, with per-model values from the registry. It drops slots from 4 to 2 to 1 until the estimate fits under MemTotal minus 1.2 GiB. The decision is in `generation.json` under `memory_guard`.

## n_cmpl experiment

`--n-cmpl` sends samples 1 and up of a task as one `/completion` request with `n_cmpl`: one prompt evaluation, several completions. b12904 gives completion i the seed + i, so the seeds match the normal sample plan. It is off by default, and the chat path always sends samples one by one.

## Generation in detail (`gen/`)

- **Prompt** (`gen/prompts.py`, protocol `v3-whole-fn-1`): a short system prompt (one fenced rust block, the whole function with the exact signature, standard library only, no main, no tests, no comments), then the task's `prompt.md`, a `Signature:` line and the signature in a rust fence.
- **Prefill**: the reply is started with "```rust" and a newline. So the stop string "\n```" can only match the closing fence. The stored reply (`raw_completion`) is the whole assistant turn: the prefill, the generated text, and the closing fence when that is what stopped it. Common chat end markers are stop strings too.
- **Server** (`gen/server.py`): flags come from `llama-server --help`; a flag the build lacks is never passed. It uses `--load-mode none`, 4 slots, 4096 tokens of context per slot, 4 threads, reasoning off, no web UI, 127.0.0.1 on a free port, and a log file. It is always killed, with its whole process group.
- **Requests** (`gen/generate.py`): the chat is templated with `/apply-template`, the prefill is added, and the text is tokenized once per task. A doubled BOS token is removed. Then `/completion` is called with the tokens, so every model gets one BOS. Up to 4 requests run at once.
- **Samples**: sample `s0` is temperature 0, seed 1. Samples `s1` and up are temperature 0.7 with seeds 1001, 1002, and so on. Later samples of a task wait for `s0` of that task, so the same prompt can come from the server's cache. `cache_n` is recorded per request.
- **Failures**: a request that fails or times out is written with `stop_reason: "error"`. It is never dropped. If the server dies, it is restarted once.
- **Output**: `candidates/<model>/<task>/<sample>.json` and `gen/<model>/generation.json` (machine, model hash, server flags, wall time, tokens, per-request cache numbers), plus the templated prompts.
- There is no "stop when solved" option. Generation cannot grade, so it cannot know.

`v3-body-only-1` is kept for a later A/B test: the model writes only the body, and the generator stores a wrapped copy in `wrapped_completion` next to the untouched `raw_completion`.

## Reading the board (`board/board.md`)

- **Header**: run id, commit, suite hash (checked against `catalog.json`), evaluator hash, hidden seed, llama.cpp build, and per model the GGUF sha256, the architecture and the CPU.
- **pass@1** is the temperature 0 sample. **pass@k** means any of the first k samples passed. **Mean pass rate** is passes over all samples. Each rate shows the count and a Wilson 95% interval.
- **Ranking**: by pass@K (all samples), then pass@1, then mean pass rate. The "vs next" column runs an exact McNemar test on per-task pass@K against the next model. "not separable" means p > 0.05: the data does not show which of the two is better, whatever their order in the table.
- **Configuration**: model, protocol, request path and sampler. The column list under "Columns" names the configuration of each column, because one model can run in several configurations.
- **Cost**: tasks solved per generation hour, generated tokens per solved task, and generated tokens per second of generation wall time (load included). "hit token cap" is the share of replies that ran out of tokens.
- **Model x task**: samples passed over samples run.
- **What each model adds**: for each pair, how many tasks the row model solves that the column model does not. The greedy order shows which models to keep if each one must add new solved tasks.
- **Incomplete models** are listed with reasons and never ranked. A model is incomplete when a grade is missing or invalid, when a grade is `infra`, or when any of its requests ended with a generation error.

Compare two models by hand:

```
python3 -m v3.board.build_board compare --grades eval-out/grades --expected eval-out/expected.json --a A --b B --k 2
```

## Rounds, the log and sets

Every attempt is graded by a deterministic filter, so every attempt is a free, exact label. This part uses those labels to find, for each type of task, a short ordered list of ways to ask (a "set") and to run down it.

### Configurations (`configs/`, `rounds/configs.py`)

A configuration is one way of asking one model: `v3/configs/<id>.json` with the model (registry id), protocol, samples K, sampler, reasoning and n_predict (each a value or `"model"` for the registry value), kind (`fresh` or `repair`) and runner (`arm64` or `x64`). `python3 -m v3.rounds.configs check` validates them all. The starter library has one `fresh` configuration with K=4 for each of the 11 registry models (`<model>-fresh`) and one `repair` configuration with K=2 for each model of 8B and up, counted by total parameters (`<model>-repair`). Repair with compiler errors is measured to pay only for models of about that size; smaller ones should just sample again.

### Repair (`rounds/repair.py`, protocol `v3-repair-1`)

A task gets a repair prompt when every earlier attempt at it in this run failed and at least one failed with `compile_error` or `signature_mismatch`. The prompt holds the task text and signature, the failed source with the fewest rustc errors (a signature mismatch counts as zero), and the evaluator's repair-safe compiler text. A failure on a public example may also be shown; those examples are already in the task text.

Nothing from the hidden test run may reach a prompt. The builder reads a grade only through `safe_view()`, which copies fields from an allow-list (identity, status, rustc codes, diagnostics, sources, compiler error counts, public failures) and nothing else. In the workflow the allow-list is applied twice: each evaluate job exports redacted grades as artifact `r<N>-repair`, and later rounds download only those. A generation job never holds a grade, the hidden seed or a behaviour hash. The tests put hidden data into every other field and check that none of it comes out.

### Rounds (`rounds/planner.py`, `.github/workflows/v3-round.yml`)

A round is one configuration on a list of tasks: generate, then evaluate. The next round gets the tasks still unsolved. A repair round keeps only the tasks it can build a prompt for; a round with nothing to attempt passes its tasks on. `v3-round.yml` is a reusable workflow with three jobs:

| Job | Permissions | What it does |
| --- | --- | --- |
| prepare | none | plans the round; for repair, reads the earlier `r<N>-repair` artifacts |
| generate | contents: read | one job per shard of the task list, on the configuration's runner; uploads `r<N>-cand-s<i>` |
| evaluate | none | joins the shards, then the same commands as `v3-run.yml` (run_eval in Docker, complete, board); gives back the unsolved tasks; uploads `r<N>-eval` and `r<N>-repair` |

### A set-run (`.github/workflows/v3-set-run.yml`)

GitHub Actions cannot loop, so six rounds are written out. Round i runs only when the list has an i-th configuration and round i-1 left something unsolved. The plan job picks each round's configuration and the hidden seed (the same way as `v3-run.yml`: only evaluate jobs get it, and it is published afterwards; it is the same for every round, so behaviour hashes can be compared across rounds). A report job (no permissions) merges the rounds and writes the board to the job summary. The publish job, the only one that can write, commits `results/v3/<run id>/` (per round folders, `outcomes.json`, `attempts.jsonl`, `board.md`) and `results/v3/log/attempts-<run id>.jsonl`.

```
gh workflow run v3-set-run.yml --ref <branch> \
  -f configs=qwen35-4b-fresh,qwen35-9b-fresh,qwen35-9b-repair \
  -f tasks=grid_walk,ring_ops,sum_money -f max_rounds=3 -f shards=2 -f publish=false
gh workflow run v3-set-run.yml --ref <branch> -f set=write-function -f tasks=all -f publish=true
```

`set=write-function:<family>` uses the set for one task family. An explicit `configs` list is logged as `benchmark` picks.

### Exploration

In a set-run, each round's configuration is replaced, with probability `explore` (default 0.10), by one drawn uniformly from the configurations outside the set. Every pick is logged with `picked_by` (`set`, `explore` or `benchmark`) and its pick probability, so a later learner can weight explored rows by 1/p. There is no online learner yet; the set builder does not need weights because every estimate it makes is per task and configuration.

### The outcome log (`rounds/log.py`)

One JSON line per attempt (schema `v3-attempt-1`): attempt id, timestamp, run, round, task id, type, family and hash, configuration id, kind and K, model and model file sha256, protocol, sampler, temperature, reasoning, sample index, picked_by, pick probability, status, accepted, reject stage, tokens in and out, generation seconds (the request's wall time), runner seconds share (the generation job's wall time divided by its attempts, load included; this is what the set builder uses as cost), evaluator seconds, runner arch, CPU, llama build, evaluator hash, suite hash and behaviour hash. Rows never hold code, prompts or hidden test data. `python3 -m v3.rounds.log backfill --run-dir results/v3/<run>` turns a published `v3-run.yml` folder into rows (`benchmark` picks with probability 1; the configuration id is the matching library one, or `adhoc.<model>.<protocol>.k<K>`).

`behaviour_hash` is set by the evaluator for every candidate whose hidden run happened: the sha256 of the runner's hidden-mode outputs file. Two candidates of one task with the same seed and the same hash behaved the same on every hidden case. It is for studying whether agreeing samples are more often right, without the reference.

### Sets (`sets/build_sets.py`)

`python3 -m v3.sets.build_sets` reads the log and writes `v3/sets/<task type>.json` and a markdown report. For each task type (now `write-function`) and each task family, plus `_all`:

1. It keeps rows of the current task versions that are real labels.
2. A fixed 20% of tasks (by a hash of the task id) is a test split and is never used to choose.
3. For each task and configuration it estimates the chance that one round of that configuration (K samples) solves the task.
4. It adds configurations one by one, each time the one with the largest expected gain in "task solved within the set" per runner-second, given what the set already solves. This is worked out task by task on measured data, so two models that fail the same tasks do not add to each other. A candidate only joins when a bootstrap over tasks puts its gain above zero. At most 8 members; a repair configuration never comes first.
5. It reports the expected solved share and accepted tasks per runner-hour with intervals, on the chosen tasks and on the test split, a leave-one-family-out check, and says "not enough data" plainly when the intervals are wide.

A set file holds the ordered configuration ids, the set version, the data window it was built from (runs, dates, row counts, hashes), the stop rule and the expected numbers. Other task types (for example `kill-mutant`) will get their own set file with the same shape.

## Tests

`python3 -m unittest discover` from the repo root. The generation tests use a fake `llama-server` (`gen/tests/fake_llama_server.py`) that answers like b12904, including slow, failing, hanging and crashing requests. The stop rule is checked against the real replies saved under `results/`.
