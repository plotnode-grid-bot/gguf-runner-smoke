# GGUF runner smoke and arena

Eight small Q4_K_M coding models, one per GitHub-hosted runner, scored on a public repo so the machine is the 16 GB one.

The repository is **public on purpose**. On 2026-12-01 a public `ubuntu-latest` runner measured 4 vCPU, 16 GB RAM, and about 145 GB of disk. A private repo's standard runner is 8 GB. Two of the larger models do not fit in memory together, so every job loads one model.

| Workflow | Question it answers | When to run it |
| --- | --- | --- |
| [gguf-smoke](.github/workflows/gguf-smoke.yml) | Does this GGUF load and answer one short prompt? | After changing the llama.cpp pin, a filename, or the runner image. |
| [gguf-arena](.github/workflows/gguf-arena.yml) | Which model is best on the checked-in tasks? | When you want a ranking. This is the one that writes `results/latest`. |

## Which model is best

Hidden unit tests decide. Each model is given the same five Python tasks and never sees the tests. A task counts only if every test for it passes. If two models pass the same tasks and the same number of tests, they **tie**. Generation speed and memory are printed and do not break that tie.

A model vote is optional and is not the score. See [docs/SCORING.md](docs/SCORING.md) for why, and for what HumanEval, SWE-bench, and an ensemble voter actually are.

Actions → GGUF arena → Run workflow. Leave **vote** off unless you want the extra pass. **publish** commits the board to [`results/latest`](results/latest) on `main`.

## How the pieces connect

```mermaid
flowchart LR
  plan[plan reads models.json]
  gen[one job per model]
  rank[rank by hidden tests]
  pub[commit results/latest]
  ballots[blind the answers]
  vote[one vote job per model]
  tally[majority per task]
  plan --> gen --> rank --> pub
  gen --> ballots --> vote --> tally --> pub
```

The vote path runs only when the vote input is on. The key that maps letters back to model names is not given to the voters.

Read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the files and [docs/RUNBOOK.md](docs/RUNBOOK.md) for how to run, add a task, and add a model.

## Models

`models.json` is the list. `wave` is `light` (about 2.4–2.9 GB) or `rest` (about 4.4–5.7 GB). Arena and smoke both read that file. The fit smoke already showed every file loads on the 16 GB runner at context 2048, with peak RSS from about 3.9 GiB to 8.9 GiB.

## What is deliberately not here

This is not HumanEval and not SWE-bench. Five original tasks are enough to rank these eight models without spending a day of runner time, and they are not a famous benchmark the models may have memorized. Add tasks when you want a stronger claim. The claim a leaderboard makes is only as wide as the tasks in `tasks/catalog.json`.
