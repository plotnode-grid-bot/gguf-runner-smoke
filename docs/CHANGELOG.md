# Changelog

Newest first. Dates are UTC days.

## Concurrency measured; the attempt log says how an attempt failed

- **Concurrent jobs on this account are 7 to 9, not the documented 20.** The first account hits exactly 20, so the figure is reachable; this one, a day old, does not. Not per-architecture, not a queueing artefact, not per-repository, and the first account's earlier ceiling of 10 was a cap agreed with another team rather than GitHub's. `docs/notes/concurrency-2026-12-03.md` has the record, FINDINGS 11f the summary. New: `.github/workflows/concurrency-probe.yml` and `scripts/peak_concurrency.py` to re-measure instead of assuming. The first suite-2 round here (47210061585) was dispatched, held at 6 of 39 jobs, and was cancelled at the owner's request to clear the queue; nothing from it was published.
- **The attempt log is written by a board run**, not only by a set-run. `v3-run.yml`'s publish job commits `results/v3/log/attempts-<run id>.jsonl`; the hand backfill it relied on appeared in no runbook.
- **Rows say how an attempt failed, not only where it stopped**: `rustc_codes`, `first_fail_index` and `fail_cases`, read out of the grade records the judge already wrote. Codes accumulate from the first check onwards, so an accepted attempt can carry codes its one autofix round repaired, which separates "compiled first time" from "was repaired into something that runs". No hidden test material moves: only a case number is taken, never an input or an expected answer.
- **`task_subfamily` is recorded beside `task_family`.** The catalog has always carried both (3 families, 31 subfamilies) and `load_catalog` dropped the finer one, so no row could record it. Nothing selects by it yet.
- **Run 47183100659 imported from the first account.** Meant as the stability check for the top four; all 1,328 replies are byte-identical to run 47036852701's, so arm64 generation reproduces exactly and repeating a configuration measures the hidden seed rather than the model. Between 0 and 18 percent of each model's accepted answers pass one seed and fail another. FINDINGS 11e.
- **`v3-selftest` is green again.** It was red on both accounts on one test, and the cause was not the pipeline: the differential's sensitivity step calls `cargo mutants --list`, nothing installs cargo-mutants, and the failure was swallowed into an empty sibling list, so the method reported "insensitive" for a measurement never made. The listing failure now raises and the result kind is `sensitivity_unchecked`, kept and never dropped. The check still needs cargo-mutants on the runner to run for real.
- **Training on our own filter's labels** teaches the model the filter's blind spots, which no board can detect because every board uses the same filter. Recorded as a constraint; the roadmap row now requires a hand audit of the training corpus before a tuned model is reported as better.
- New notes: `docs/notes/always-on-loop-design.md` (a 24/7 scheduling loop, proposal only) and `docs/notes/phase5-training-research-brief.md` (the feasibility question for training our own models, for outside researchers).

## Moved to the second account

- The repo now runs on the owner's second account (`plotnode-grid-bot`), which is dedicated to these runs and has the full 20 concurrent runners. `v3-run.yml`'s generate matrix goes from `max-parallel: 10` to `20`. The first account keeps its history and any run still in flight there.
- `seconds_per_attempt` in `v3/models.json` was measured on the 42-task suite and runs 7 to 80 percent low for suite 2, which under-shards every model (gemma4-e4b was the worst: 26.251 against 47.715 measured). The ten models with suite-2 data are refreshed from runs 47036852701 and 47154739110, by the same method as before: generation `wall_s` over requests. The other six keep their 42-task hints, noted as low in the registry.
- gemma4-26b-a4b had no hint at all, so `auto` gave it one shard for about 389 minutes of work against a 280 minute deadline: it would have come back incomplete on any suite-2 run. It is now 70.262 s per attempt, three shards.

## Mutant evaluator: baseline exclusions

- The mutant evaluator no longer calls a whole package `infra` when one of its test targets fails on the unmodified code. Such a target is excluded from every later suite run of that package, listed in the evaluation record, in each grade (`suite_excluded`) and on the board; a repository check that fails at baseline is still `infra`. If no passing target covers the mutated file, the grade is `not_checkable`. Cause in run 47047548090: the privacy-gate `test:cli` tests write scratch dirs under the read-only tree of the suite sandbox.

## Generation shards

- `v3-run.yml` has a `shards` input (`auto` or 1 to 8) that splits a model's tasks over several generate jobs, sorted and dealt round robin. `auto` sizes it from a new optional `seconds_per_attempt` hint in `v3/models.json`. Shards are joined by `v3/gen/shards.py fold` before grading; a missing shard makes the model incomplete. One shard is unchanged.

## 2026-12-03

- Suite 2 board for the other four models (run 47154739110); sets rebuilt with all ten; a quant surprise noted (IQ3 Gemma 26B outscored Q3_K_M, intervals overlap). See FINDINGS 11d.

- New, in progress: `v3/jobs/saw/` and `saw-boundary.yml`, a confinement test for the S.A.W. agent login on a throwaway stand-in brain. Deterministic oracle and Layer A checks; models may propose attack scripts (Layer B) whose scripts never leave the runner in the clear; real findings encrypted to the owner. Runner body waits on sawbones-labs' definitions file and `--kit-only`; the workflow refuses until a pinned commit has both.

- New: `saw-probe.yml` and `v3/jobs/saw/probe_runner.sh`, one hand-started job that records what a hosted runner offers for watching a test user (audit, fanotify, KVM, BTF, per-user network drop, the systemd device filter). Input to the S.A.W. agent-boundary tests.

- Mutant evaluator: the suite sandbox gives the build's scratch folder (`<tree>/target/tmp`, cargo's `CARGO_TARGET_TMPDIR`) its own small writable tmpfs. The rest of the tree stays read-only; no network, capability or host access is added. Integration tests that write there (the target project's privacy-gate CLI tests) now run instead of being excluded.
- The 13 tasks no model solved on the first suite-2 board were checked one by one (`docs/notes/unsolved-13.md`). No prose defect: a solution written from each prompt alone passed all 13 on the first run, and every failure breaks a stated rule. `gnu_time_block` and `metrics_record` are too big for the 1,024-token reply cap (20 of 24 replies cut off each); that needs a decision, not a prose fix. No task changed.
- First board on suite version 2 (run 47036852701, 6 models, 83 tasks, 4 samples, generation split across runners): complete for every model. See FINDINGS section 11c.
- First per-family sets from suite 2 (`results/v3/sets/sets-2026-12-03b.md`).
- Mutant killers on target commit 68fa22f (run 47047548090): the evaluator graded every privacy-gate mutant "infra" because that package's CLI tests fail inside the run sandbox on the unmodified code. Fix in progress.
- Generation shards (`shards` input, `auto` by default) and the mutant job's const fn reach proof, pre-filter and refresh are on `main`.

## Suite version 2 (2026-12-03)

- Task suite version 2: 83 tasks, all admitted. Families: text 32, numeric 22, state 29. Every task has a non-empty `subfamily`, and `build_catalog.py` enforces the three families.
- Added 38 tasks net: 39 from the second authoring round and six log and record parsing tasks (now in `text`), less `parse_ipv4`.
- Removed `isqrt_ceil_div`, `next_pow2_align` and `merge_k_sorted`: a standard-library call or a textbook short form solves each, so they do not measure what the suite is for.
- Boards run so far used suite version 1 (42 tasks); they are unchanged.

## 2026-12-02

Status as of 2026-12-02. This is what landed on `main` on that day, from the commit history, in plain words (the outage entry is from the planning notes).

### Mutant acceptance in a `const fn`

- v3-run: back to at most 10 generate jobs at once (briefly 17). Other teams share the account's 20 concurrent jobs.

- `v3/realwork/accept.py`: a correct test on a mutant inside a `const fn` is no longer reported as "the mutant did not compile". The reach probe is illegal there, so the kill is decided on the exact mutant and reach is proven on a second build where that one fn loses `const`. The verdict now carries `reach` (`probe` or `const_fn_demoted_probe`) and `status`. If the fn is needed by other const code, the status is `not_checkable` (exit code 3), not a verdict on the test. `--preflight` finds those mutants up front. Ordinary functions are checked exactly as before.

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

### Later the same day

- New, parked: `v3/jobs/quorra/` and `v3-quorra.yml`. A model labels requirement scenarios and a plain script counts where it differs from the human answer sets. Hand-started only. One run on corpus E6.
- Generator: a `quorra:DIR` task source. Sources whose replies are not code use the plain request path.
- Fix: the behaviour hash was empty on hosted runners because `docker exec` into the outbox holder fails there (exit 128). The evaluator now falls back to a one-shot read-only container and prints the reason. `v3 selftest` is green again.
- Runner losses: four generate jobs ended with "The runner has received a shutdown signal" (three large models and one 6.7B). Cause not established. They are re-run once their runs finish.
- Scoping study for a second public project merged under `v3/jobs/scoping/`.
- Roadmap: order of work set by the owner. Our own tests, then the target project (including QUORRA), then other projects.
- 42-task baseline complete for all models; sets version 3 (four configurations, 8 of 8 held-out tasks).
- Memory fix confirmed on four large models (no swap, all finished). Evaluator: a runner that stops before its first case is a failed answer, not infra.
- QUORRA: E6 adjudicated by people; two real gaps found by small models (D-105, D-106). `adjudicated.json` per corpus; the table reports confirmed gaps per model.
- First full board, first sets and the QUORRA table published; see FINDINGS section 11b.
- Runner deaths: cause found and fixed, see FINDINGS section 11a. Memory guard now sizes the KV cache from the model header.
- Runner deaths, first step. The generator now prints a memory line every 30 s and passes `--cache-ram 0` (the pinned server build keeps a RAM prompt cache of up to 8,192 MiB by default). An A/B with the cache on and off is running.
- First mutant-killer run on the target project finished: each of three models killed 8 or 9 of 16 at four samples; 10 of 16 were killed by at least one.

### Outage

- GitHub Actions had a major outage from about 16:26 UTC. It cost one baseline run half of its result files, and one push did not start CI. Both were run again by hand. See [RUNBOOK.md](RUNBOOK.md#during-a-github-outage).

## 2026-12-01 and earlier

The frozen baseline: arena, harness, search, bench and smoke workflows, and the boards under `results/`. The baseline was hardened (pinned actions, image, llama.cpp build and model files, no stored token, unit tests on push, search frozen, ranking fails closed). See [ARCHITECTURE.md](ARCHITECTURE.md#the-frozen-baseline).
