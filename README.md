# GGUF runner smoke and arena

Eight small Q4_K_M coding models, one per GitHub-hosted runner, scored on a public repo so the machine is the 16 GB one.

## Read this first: what the boards can and cannot say

The boards here are **smoke only**. A suite has 3 to 5 tasks and each model gets one answer per task. That is too little to rank models. A board can show that a model loads and can sometimes write compiling code. It cannot say which model is better.

Because of that, the roster and the pool search are **frozen**. The search workflow stops at once unless you set `override_freeze`. It stays frozen until the v3 suite has 40 admitted tasks.

A new pipeline is being built under `v3/`. The workflows and scripts in this file stay in service as a frozen baseline so old results remain comparable. A model that is missing a task, or whose run died from the machine and not from the model, is listed as incomplete and is not ranked.

The repository is **public on purpose**. On 2026-12-01 a public `ubuntu-latest` runner measured 4 vCPU, 16 GB RAM, and about 145 GB of disk. A private repo's standard runner is 8 GB. Two of the larger models do not fit in memory together, so every job loads one model.

| Workflow | Question it answers | When to run it |
| --- | --- | --- |
| [gguf-smoke](.github/workflows/gguf-smoke.yml) | Does this GGUF load and answer one short prompt? | After changing the llama.cpp pin, a filename, or the runner image. |
| [gguf-arena](.github/workflows/gguf-arena.yml) | Which model is best on the checked-in tasks? | When you want a ranking. Python writes `results/latest`. Rust writes `results/rust/latest`. |
| [gguf-bench](.github/workflows/gguf-bench.yml) | How fast is prefill and decode, with no task? | When you want pp512 / tg128 numbers. |
| [gguf-search](.github/workflows/gguf-search.yml) | Does the next allow-listed model beat the weakest roster slot? | After a baseline board exists. See [docs/LOOP.md](docs/LOOP.md). |

## Which model is best

Hidden unit tests decide. Each model is given the same tasks and never sees the tests. A task counts only if every test for it passes. If two models pass the same tasks and the same number of tests, they **tie**. Wall clock and tokens per second are printed and do not break that tie.

A model vote is optional and is not the score. See [docs/SCORING.md](docs/SCORING.md). The Python suite, the harder Rust suite, and what is deliberately not HumanEval or SWE-bench are in [docs/SUITES.md](docs/SUITES.md). Every number the runs record is in [docs/METRICS.md](docs/METRICS.md).

Actions → GGUF arena → Run workflow. Leave **vote** off unless you want the extra pass. **publish** commits the board. Every published board is also copied to `results/runs/<run-id>/` and left there.

## How the pieces connect

```mermaid
flowchart LR
  plan[plan reads models.json]
  gen[one job per model]
  rank[rank by hidden tests]
  pub[commit the board and results/runs]
  ballots[blind the answers]
  vote[one vote job per model]
  tally[majority per task]
  plan --> gen --> rank --> pub
  gen --> ballots --> vote --> tally --> pub
```

The vote path runs only when the vote input is on and the suite is Python. The key that maps letters back to model names is not given to the voters.

Read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the files and [docs/RUNBOOK.md](docs/RUNBOOK.md) for how to run, add a task, and add a model.

## Models

`models.json` is the eight on the board. `pool.json` is the menu of single-runner GGUFs search is allowed to try, about 40 of them, in try order. A file over 11 GiB is refused (set `MAX_GGUF_BYTES` to change the cap). Models that need several runners wait until a suite exists where the single-runner models are short of a sweep. `wave` is `light`, `rest`, or `probe` (the three-model rung check). Arena, smoke, bench and search resolve a model id from the roster or the pool. The fit smoke already showed every current roster file loads on the 16 GB runner at context 2048.

## What is deliberately not here

This is not HumanEval and not SWE-bench. The claim a leaderboard makes is only as wide as the tasks in that suite. Add tasks when you want a stronger claim. Do not delete old `results/runs/` directories. That history is the dataset.
