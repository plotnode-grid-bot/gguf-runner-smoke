# GGUF runner: propose, then prove

Status as of 2026-12-03.

This repo runs small open-weight coding models on free GitHub-hosted runners and checks what they write.

1. A model **proposes** Rust code (a function today, tests later).
2. A **sandboxed evaluator** compiles it and runs it. It is the only judge.
3. No model output is ever trusted. No model grades anything, not even itself.
4. Everything runs on free runners: 4 vCPU, 16 GB RAM, no GPU.
5. Every number is kept with the run id or file it came from.

The repo is **public on purpose**. A public repo gets the 16 GB standard runner. A private repo gets 8 GB, and the larger model files would not load. Do not make it private.

## Hard limits

| Limit | Value | Where it comes from |
| --- | --- | --- |
| Runner | 4 vCPU, about 15.6 GiB RAM, no GPU | lab probes, for example `results/lab/46936021433/` |
| One model per runner | The largest file that loaded in the lab is 12.0 GiB, and the highest peak is 13.2 GiB. Splitting one model over runners is parked | [docs/FINDINGS.md](docs/FINDINGS.md) |
| Generation job | 340 minute job limit, new requests stop after 280 minutes | `.github/workflows/v3-run.yml` |
| Candidate code | Compiled with no network. Run in a Docker sandbox with no network, no secrets, a read-only root and limits on memory, processes and time | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| Evaluate and publish | x64 only, because the sandbox images are x64 | `v3/eval/images.json` |
| Task code | Rust standard library only. No outside crates. Builds offline | [docs/TASKS.md](docs/TASKS.md) |
| Hidden test inputs | Come from a seed picked per run. A model never sees them | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| Write access | Only the publish job can write to the repo | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |

## What works today

Status as of 2026-12-03.

| Part | State | Where to read more |
| --- | --- | --- |
| Task suite | 83 tasks in the catalog (three families), each with a reference solution and 8 to 14 known-wrong versions | `v3/tasks/catalog.json`, [docs/TASKS.md](docs/TASKS.md) |
| Admission test | Runs in CI on every change to a task or to the task kit | `.github/workflows/v3-admit.yml` |
| Evaluator | Runner and judge are separate programs in separate containers. Hostile test answers are contained | `.github/workflows/v3-selftest.yml`, [v3/eval/README.md](v3/eval/README.md) |
| Generation | One `llama-server` per model with four slots, on arm64 by default | [v3/README.md](v3/README.md) |
| Model registry | 16 models with pinned revision and sha256 | [docs/MODELS.md](docs/MODELS.md) |
| Board | Wilson intervals, exact McNemar test, incomplete models never ranked | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| Lab | Seven engine experiments, 18 run directories (one is empty) | `results/lab/`, [docs/FINDINGS.md](docs/FINDINGS.md) |
| Real-work check | Mutant-killer job for a public Rust workspace. Two runs done; the sensitivity step of the pre-filter needs `cargo-mutants` on the runner and so has not run yet | [v3/realwork/README.md](v3/realwork/README.md) |
| Rounds, attempt log, sets | On `main` and run. A board run commits its own attempt log; sets are built per task family | `v3/rounds/`, `v3/sets/`, [docs/ROADMAP.md](docs/ROADMAP.md) |
| Concurrency | Measured, not assumed: 7 to 9 jobs at once on this account against a documented 20 | [docs/notes/concurrency-2026-12-03.md](docs/notes/concurrency-2026-12-03.md) |

## Quick start

You need the `gh` CLI and write access to the repo. Every run is started by hand. Replace `main` with a branch name to test a branch.

```bash
# 1. A board: two small models on three tasks, nothing committed
gh workflow run v3-run.yml --ref main \
  -f models=qwen35-4b,gemma4-e2b -f tasks=grid_walk,ring_ops,sum_money \
  -f samples=2 -f publish=false

# 2. A lab measurement: memory arms for one model on arm64
gh workflow run gguf-lab.yml --ref main \
  -f experiment=memory -f models=qwen35-9b -f runner=arm64 -f publish=false

# 3. Admission: every task, on a real runner
gh workflow run v3-admit.yml --ref main

# 4. The self-test: unit tests and the Docker containment test
gh workflow run v3-selftest.yml --ref main
```

Then open the run in Actions. The board is in the job summary of the `evaluate` job. The full list of commands, with what to look at afterwards, is in [docs/RUNBOOK.md](docs/RUNBOOK.md).

Local checks that need no runner:

```bash
python3 -m unittest discover          # lab, v3/board, v3/eval, v3/gen (more in docs/RUNBOOK.md)
python3 v3/taskkit/admit.py grid_walk # admit one task (needs cargo)
```

## Layout

| Path | What is in it |
| --- | --- |
| `v3/` | The current pipeline. [v3/README.md](v3/README.md) explains it |
| `v3/tasks/` | One directory per task, plus `catalog.json` |
| `v3/taskkit/` | Builds the runner and judge for a task. Admission test. Catalog builder |
| `v3/gen/` | Generation: prompts, server control, request paths, memory guard, registry loader |
| `v3/eval/` | The trusted evaluator and its sandboxes |
| `v3/schema/` | Candidate and grade record shapes |
| `v3/board/` | Turns grades into the board, with statistics |
| `v3/realwork/` | Mutant-killer survey and acceptance check for a public Rust workspace |
| `v3/models.json` | The v3 model registry |
| `lab/` | The engine lab: scripts and unit tests. [lab/README.md](lab/README.md) |
| `results/lab/` | Lab results, one directory per run id |
| `results/v3/` | Published v3 boards. It appears after the first run with `publish=true` |
| `pins.json` | The pinned llama.cpp builds, by architecture |
| `.github/workflows/` | `v3-run`, `v3-admit`, `v3-selftest`, `v3-round`, `v3-set-run`, `gguf-lab`, `ci`, `concurrency-probe`, and the frozen baseline workflows |
| `docs/` | The documents listed below |

## The old baseline is frozen

The first version of this repo (the arena, harness, search, bench and smoke workflows, and the boards in `results/latest`, `results/rust`, `results/rung2`, `results/harness`, `results/runs`) is kept as a frozen baseline. Its boards are **smoke only**: 3 to 5 tasks and one answer per model is too little to rank models. They stay so old results remain comparable. Do not delete `results/runs/`. The split workflow (`gguf-split.yml`, `split.json`, the `scripts/split_*` files, `scripts/tailscale_up.sh`, `scripts/rpc_gate.py`) is parked and must not be run or changed. See "The frozen baseline" in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Documents

| Document | What it answers |
| --- | --- |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How the pipeline works, who is trusted with what, the board statistics, the frozen baseline |
| [docs/RUNBOOK.md](docs/RUNBOOK.md) | How to do each job, with the exact commands |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Phases with proof, planned work, and what is not planned |
| [docs/FINDINGS.md](docs/FINDINGS.md) | Measured facts, each with its run id |
| [docs/MODELS.md](docs/MODELS.md) | The registry, the current entries, licences, reasoning models |
| [docs/TASKS.md](docs/TASKS.md) | The suite by family, admission, the second reader, how to write a task |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | What changed, by date |
| [v3/README.md](v3/README.md) | The v3 workflow and generation in detail |
| [v3/eval/README.md](v3/eval/README.md) | The evaluator and its sandboxes |
| [v3/taskkit/README.md](v3/taskkit/README.md) | The task kit and the task checklist |
| [v3/schema/README.md](v3/schema/README.md) | Candidate and grade records, statuses |
| [v3/realwork/README.md](v3/realwork/README.md) | The mutant-killer survey |
| [lab/README.md](lab/README.md) | The lab experiments and their flags |
| [docs/LOOP.md](docs/LOOP.md), [docs/SUITES.md](docs/SUITES.md), [docs/SCORING.md](docs/SCORING.md), [docs/METRICS.md](docs/METRICS.md) | Frozen baseline documents, kept as written |

## Project state

The full current state of the project is in [docs/HANDOFF.md](docs/HANDOFF.md).
