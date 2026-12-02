# Changelog

Newest first. Dates are UTC days.

## 2026-12-02

Status as of 2026-12-02. This is what landed on `main` on that day, from the commit history, in plain words (the outage entry is from the planning notes).

### Trust boundary (phase 1)

- The evaluator under `v3/eval/`. It extracts Rust from a reply, scans it, compiles it with no network, tries the compiler's own fix once, and runs it in a sandbox.
- Runner and judge are two programs in two containers. The candidate never shares a process, a build or an output stream with the reference.
- Grade records can only be written by the evaluator. A completeness check fails closed: a model with a missing, invalid or `infra` grade is incomplete and is not ranked.
- Fixes found when the pieces were joined: a generation error is `infra`; the judge cache is safe across processes; one outbox per candidate; case counts always add up to the planned total.
- Hostile test answers and the Docker containment test, run by `v3-selftest.yml`.

### Tasks (phase 2)

- The task kit under `v3/taskkit/`: runner and judge builders, admission test, catalog builder.
- 42 tasks in `v3/tasks/`: 7 ported from the old suites and 35 new. Each has 8 to 14 known-wrong versions.
- `v3-admit.yml` runs admission in CI on every change to a task or to the kit.
- A second-reader pass over the task prose. One unclear sentence in `kv_line` was fixed and the catalog rebuilt.
- The real-work survey and acceptance check for mutant-killing tests under `v3/realwork/`. No model was run.

### Generation, board and workflow (phase 3 and 4)

- `v3/gen/`: prompts, a `llama-server` wrapper with four slots, the generator, the plan helper, and tests with a fake server.
- `v3-run.yml`: a plan job, one generate job per model, an evaluate job with no permissions, and an optional publish job.
- `v3/board/`: pass rates with Wilson intervals, exact McNemar tests against the next model, "what each model adds", cost columns, configuration labels, architecture.
- An arm64 generation lane. The llama.cpp b12904 arm64 tarball is pinned in `pins.json`.
- The v3 model registry `v3/models.json` with per-model settings, four request paths, and a memory guard. Sixteen models by the end of the day.
- The `n_cmpl` experiment flag, off by default.

### Lab

- The lab workflow `gguf-lab.yml` and its scripts, and 18 run directories under `results/lab/`: memory, threads, determinism, batched, server, and load tests of large models. See [FINDINGS.md](FINDINGS.md).

### Documentation

- README, ARCHITECTURE, RUNBOOK rewritten for v3.
- New: ROADMAP, FINDINGS, MODELS, TASKS, CHANGELOG.
- LOOP, SUITES, SCORING and METRICS kept as written, with a banner that says they describe the frozen baseline.
- No code, workflow or task was changed by the documentation work.

### Outage

- GitHub Actions had a major outage from about 16:26 UTC. It cost one baseline run half of its result files, and one push did not start CI. Both were run again by hand. See [RUNBOOK.md](RUNBOOK.md#during-a-github-outage).

## 2026-12-01 and earlier

The frozen baseline: arena, harness, search, bench and smoke workflows, and the boards under `results/`. The baseline was hardened (pinned actions, image, llama.cpp build and model files, no stored token, unit tests on push, search frozen, ranking fails closed). See [ARCHITECTURE.md](ARCHITECTURE.md#the-frozen-baseline).
