# Architecture

Status as of 2026-12-02. The current system lives under `v3/`. The first version of the repo is a frozen baseline, described in the last section. For the commands, see [RUNBOOK.md](RUNBOOK.md).

The idea is "propose, then prove". A small model proposes code. A compiler and a large set of checks decide. Nothing a model writes is trusted, and no model output ever reaches a grade except as data to be tested.

## The v3 pipeline

Workflow: `.github/workflows/v3-run.yml`. It starts by hand. It has a plan job, one generate job per model (or per shard of a model's tasks, see the `shards` input in [RUNBOOK.md](RUNBOOK.md#shards)), one evaluate job, and an optional publish job.

```
                  +------------------------------+
  you start --->  | plan   (x64, read-only)      |  checks inputs against the registry,
                  +------------------------------+  the pool and the task catalog;
                        |            |              picks the hidden seed
                        v            | seed (only to evaluate)
   +----------------------------+    |
   | generate, one job per      |    |
   | model or model shard       |    |
   | (arm64 by default)         |    |
   |  llama-server, 4 slots     |    |
   |  writes RAW REPLIES only   |    |
   +----------------------------+    |
        | cand-<model>[-s<i>of<n>]   |
        v                            v
   +-------------------------------------------+
   | evaluate (x64, no token, no secrets)      |
   |  per reply: extract, scan, build, run     |
   |  in Docker sandboxes; runner and judge    |
   |  are separate programs                    |
   |  then: completeness check, board          |
   +-------------------------------------------+
        | artifact v3-results
        v
   +-------------------------------------------+
   | publish (only when publish=true)          |
   |  the only job that can write; copies a    |
   |  fixed set of files to results/v3/<run>/  |
   +-------------------------------------------+
```

| Stage | Runs on | What it does | What it never does |
| --- | --- | --- | --- |
| plan | x64 | Checks the inputs. Picks the hidden seed from the run id, the run attempt and 16 random bytes | Reads model output |
| generate | arm64 (default) or x64 | Downloads llama.cpp and one model, starts one `llama-server` with four slots, asks for every task and sample, uploads raw replies and metadata | Compile or run model code. Grade. Write to the repo |
| evaluate | x64 | Joins a model's shards into one model. Grades every reply. Checks that no model is missing a grade. Builds the board | Hold a token or a secret |
| publish | x64 | Copies fixed files to `results/v3/<run id>/` and commits | Run model code |

Why arm64 for generation: the free arm64 runners have four real cores and are always the same chip. A 9B model generates 14.95 tokens a second with four slots there, against 7.00 on x64 (runs 46946023586 and 46936054118). Evaluate stays on x64 because the sandbox images are x64. More detail is in [FINDINGS.md](FINDINGS.md) and [../v3/README.md](../v3/README.md).

## Trust model

### Who is trusted with what

| Part | Trusted with | Not trusted with |
| --- | --- | --- |
| Model output | Nothing. It is data | Anything |
| generate job | Read access to the repo | Writing, the hidden seed, running model code |
| evaluate job | The hidden seed. Running model code, only inside sandboxes that have no network | A token, secrets, write access |
| Build sandbox | Compiling candidate code, with no network | Holding any reference code |
| Run sandbox for the candidate | Running the `runner` program, which holds the candidate and the task driver | Holding the reference, the judge, secrets, or a way out |
| Judge | The reference and the driver. It reads the candidate's outputs file as untrusted bytes | Anything the candidate prints |
| publish job | Writing to the repo, after the fact | Running model code |

### Why generation never compiles or runs model code

In the old baseline, a model's code runs in the same job that writes its own grade file, in a folder that also holds the test files. That is two problems at once: the code could read things, and it could forge its score. In v3 the generate job only asks a server for text and stores it. It has no idea whether an answer is right. The evaluate job, which has no token, does all compiling and running. So the only place model code runs is a sandbox that holds nothing worth stealing.

### The records that cross the boundary

Two record types cross it. Full field lists are in [../v3/schema/README.md](../v3/schema/README.md).

| Record | Written by | Trust | Notes |
| --- | --- | --- | --- |
| Candidate record | A generate job | Untrusted. Every field is data | Holds the raw reply, the stop reason, tokens and timings. Unknown fields are dropped, so a field named `passed` never reaches the grader |
| Grade record | Only the evaluator | Trusted | Holds the status, the stages, the task and evaluator hashes, the seed, and a diagnostics text |

### Statuses

| Status | Meaning |
| --- | --- |
| `pass` | Every public and hidden case answered correctly and the runner exited cleanly |
| `wrong_answer` | It ran, but a case differed from the reference or has no output (a crash or a limit kill leaves cases missing) |
| `compile_error` | The candidate did not compile, even after one compiler autofix |
| `signature_mismatch` | It compiled alone, but the runner could not call the entry function |
| `banned_construct` | The source scan found a construct that could read files or the environment, or escape the rules |
| `extraction_failed` | No Rust source defining the entry function was found in the reply |
| `truncated` | The reply hit the token limit inside an unclosed code block |
| `timeout` | A per-case limit or a wall clock limit was hit |
| `infra` | Trusted code or the machine failed. Candidate code can never cause it |

`infra` makes a model **incomplete**, not failed. A candidate that crashes its runner is a failed candidate, never `infra`.

### The evaluator, step by step

Per candidate (`v3/eval/evaluate.py`): validate the record, extract the Rust source from the reply, scan it with the evaluator's own Rust lexer, build two cargo workspaces (see below), run `cargo check`, apply the compiler's own autofix once if needed, build the runner, run the public examples, then run the hidden cases. Details and the residual risks are in [../v3/eval/README.md](../v3/eval/README.md).

**Two programs per task.** The candidate never shares a process, a build or an output stream with the reference.

| Program | Built from | Holds | Runs in |
| --- | --- | --- | --- |
| `runner` | The candidate crate and the task driver | The candidate, the generator of inputs, the edge-case inputs. No reference code | A container from a distroless image. No network, read-only root, no shell |
| `judge` | The reference and the task driver | The reference. It regenerates the same inputs from the seed and compares | A second container. It gets the outputs file read-only |

The runner writes one line per case into an outputs file. The judge reads the file as untrusted bytes and prints the single result line the evaluator reads. Text a candidate prints to stdout or stderr is ignored. A crash, a kill by a limit, or a wall clock kill leaves partial outputs, and missing cases fail.

### What "hidden" means here

"Hidden" is three different things. This repo means the first two and, for the third, only part of it.

| Meaning | How it is done | Holds? |
| --- | --- | --- |
| Kept out of the prompt | The model sees `prompt.md` and the signature. Edge cases and the generator are never shown | Yes |
| Unreadable by running code | The reference is never in the candidate's build or sandbox. The source scan rejects constructs that read files or the environment. The sandbox has no network. Inputs come from a seed | Yes, with one accepted exposure: the runner holds the edge-case inputs and the generator, never expected outputs |
| Unpublished | The seed is picked per run and is not known to the generate jobs. It is published with the results after the run | Only the seed, and only until the run ends. The task files, including the reference and the edge cases, are in this public repo |

So a task is a fair test of code written at evaluation time. It is not a secret test set. Because the task files are public, a model trained later on this repo could have seen them. The roadmap keeps this in mind (see [ROADMAP.md](ROADMAP.md)).

## Tasks and admission

A task is one directory under `v3/tasks/<id>/`: `task.json`, `prompt.md`, `reference.rs`, `driver.rs` and `wrong/*.rs`. A candidate must agree with the reference on the public examples, on hand-picked edge cases, and on about 2,000 seeded random inputs. The format and the writing guide are in [TASKS.md](TASKS.md) and [../v3/taskkit/README.md](../v3/taskkit/README.md).

The **admission test** (`v3/taskkit/admit.py`) is the gate. A task is in the suite only if it passes all of these:

| Check | What it proves |
| --- | --- |
| The reference agrees with itself on public mode and on hidden mode for seeds 1 to 5, with no panic and no timeout, and one seed gives the same output byte for byte | The reference is sound and the task is deterministic |
| The do-nothing stub fails hidden mode | A model cannot pass by writing nothing |
| At least 6 wrong versions, each compiling and each failing hidden mode on every seed 1 to 5 | The tests catch the plausible mistakes |
| At least one wrong version passes the public examples | The examples are not the whole test |
| No signature line in `prompt.md`. No edge case is a public example or is quoted whole in the prompt | Hidden stays hidden |
| No `unsafe`, files, environment, processes, network, threads or include macros in the reference or the wrong versions | Task code obeys the same rules as candidates |

`v3/taskkit/build_catalog.py` writes `v3/tasks/catalog.json` with a hash per task and one suite hash. The workflow `v3-admit.yml` checks the catalog is current, runs the task kit unit tests, and admits every task. The **second reader** is a manual step: someone who has not seen the reference solves every task from the prose alone. Ambiguous sentences are fixed and the catalog rebuilt. See [TASKS.md](TASKS.md).

## The model registry

`v3/models.json` holds one row per model: repo, file, pinned commit (`revision`), `sha256`, size, licence, family, and total and active parameters. Each row carries `settings` laid over the file's `defaults`. Settings cover how thinking is handled, the sampler, extra stop markers, slots, context, the token cap, the request path, and memory numbers for the memory guard. The generator estimates peak memory before it starts the server and drops from 4 slots to 2 or 1 until the estimate fits. The full list is in [MODELS.md](MODELS.md) and [../v3/README.md](../v3/README.md).

## The board and its statistics

The board (`board.md` and `board.json`, built by `v3/board/build_board.py`) reports, for each model:

| Item | How it is computed |
| --- | --- |
| pass@1 | The temperature 0 sample passed |
| pass@k | Any of the first k samples passed |
| Mean pass rate | Passes over all samples |
| Interval | Wilson 95% interval on every rate, shown with the count |
| Ranking | By pass@K over all samples, then pass@1, then mean pass rate |
| "vs next" | An exact McNemar test on per-task pass@K against the next model in the table |
| "not separable" | The McNemar p value is above 0.05. The data does not show which of the two is better, whatever the order in the table |
| Cost | Tasks solved per generation hour, generated tokens per solved task, generated tokens per second including load, and the share of replies that hit the token cap |
| What each model adds | For each pair, how many tasks the row model solves that the column model does not. A greedy order shows which models to keep if each must add new solved tasks |
| Incomplete models | Listed with reasons, never ranked |

A model is incomplete when any expected grade is missing or invalid, when any grade is `infra`, or when any of its requests ended in a generation error. The completeness check (`v3/eval/complete.py`) runs before anything is published and fails closed. A claim that one model beats another needs the counts, the intervals and the paired test. With 42 tasks, a pass rate is known only to about plus or minus 15 points, so most neighbours will read "not separable". That is a result.

## The lab

`lab/` and the workflow `gguf-lab.yml` measure the inference engine (llama.cpp) on the hosted runners. The lab grades nothing and runs no model-written code. Its seven experiments are `probe`, `threads`, `determinism`, `memory`, `batched`, `server` and `bigmodel`. Results are JSON plus a `SUMMARY.md` per model under `results/lab/<run id>/`. Every number in [FINDINGS.md](FINDINGS.md) that is about the engine comes from there. Details are in [../lab/README.md](../lab/README.md).

## The frozen baseline

Status as of 2026-12-02. This is the first version of the repo. It is kept so old results stay comparable. Its boards are **smoke only**: a suite has 3 to 5 tasks and each model gets one answer per task, which is too little to rank models. Do not extend it, and do not delete `results/runs/`.

| Part | Files | Notes |
| --- | --- | --- |
| Arena | `.github/workflows/gguf-arena.yml`, `scripts/arena.sh`, `scripts/grade_task.py`, `scripts/rank.py` | One job per model: `llama-cli` per task, then grade in the same job. Python, Rust and rung2 suites. Optional blinded vote (`build_ballots.py`, `vote.sh`, `tally.py`) |
| Harness | `gguf-harness.yml`, `scripts/harness.sh`, `scripts/harness.py` | Protocols `harness-v1` (interface card, one repair) and `harness-v2` (also scaffolds the signature) |
| Search | `gguf-search.yml`, `scripts/roster.py`, `pool.json` (38 models) | Frozen. It stops at once unless `override_freeze` is set. The old text said it stays frozen until the v3 suite has 40 admitted tasks. The catalog now lists 42, and nothing has unfrozen it |
| Bench | `gguf-bench.yml`, `scripts/bench.sh` | `llama-bench` at pp512 and tg128. Output in `results/bench/` |
| Smoke | `gguf-smoke.yml`, `scripts/smoke.sh` | A fit check: does the file load and answer one prompt |
| Roster | `models.json` (8 models) | The eight on the baseline boards. The v3 registry is separate |
| Tasks | `tasks/` (Python), `tasks/rust/`, `tasks/rung2/`, `tasks/harness/` | Prompts, hidden tests and references of the old suites |
| Results | `results/latest`, `results/rust/latest`, `results/rung2/latest`, `results/harness/`, `results/runs/`, `results/bench/`, `results/search/` | Published boards and their per-run copies |
| CI | `.github/workflows/ci.yml` | Unit tests of `scripts/` on every push |

**Parked, must not be run or changed:** `.github/workflows/gguf-split.yml`, `split.json`, `scripts/split_*`, `scripts/tailscale_up.sh`, `scripts/rpc_gate.py`, and `results/split/`. That track tried to hold one model across several runners and is parked. See "Not planned" in [ROADMAP.md](ROADMAP.md).

How the old arena works, in short: one job per model (up to 3 at a time), each downloading llama.cpp b12904 and its own GGUF, running `llama-cli` per task (`-ngl 0`, context 2048, 512 new tokens, `--temp 0`, `--seed 1`, reasoning off), and grading with hidden tests. A rank job builds the leaderboard from the artifacts. A publish job commits it. Ties on tasks passed and tests passed stay ties. The old docs [LOOP.md](LOOP.md), [SUITES.md](SUITES.md), [SCORING.md](SCORING.md) and [METRICS.md](METRICS.md) describe it in full. Where v3 differs: v3 grades in a separate job with no token, uses a seeded generator instead of fixed tests, runs several samples per task, and reports intervals and a paired test.
