# Handoff: gguf-runner-smoke, as of 2026-12-03

This is the full picture of what has been built in this repo, what has been tested
and where testing stopped, where everything lives, and the state of the whole
effort. It is written so that a person or an agent picking this up cold can carry
on without re-deriving any of it. Run-specific numbers are refreshed as the last
queued runs land; the structure and decisions below are stable.

Shorter companions: `README.md` (orientation), `docs/ARCHITECTURE.md` (the trust
boundary), `RUNBOOK.md` (how to start each job), `docs/ROADMAP.md` (phases and what
is planned), `docs/FINDINGS.md` (measured results, section by section),
`docs/TASKS.md` (the task suite), `docs/CHANGELOG.md` (dated history).

## 1. What this is and why

Small open-weight coder models, run for free on GitHub Actions runners, used to do
real work on the owner's repos: write tests that catch planted bugs, label
requirements, parse logs, and probe the owner's own security boundaries. The rule
that governs everything: **propose, then prove.** A model only ever proposes; a
deterministic check with no model in it decides whether the proposal is good. No
model is a judge, a voter, or trusted. Nothing a model writes is executed without a
sandbox.

The system is the owner's. It began on `rafe-walker/gguf-runner-smoke` (public) and
on 2026-12-03 moved to the owner's second account,
`plotnode-grid-bot/gguf-runner-smoke` (public), which is dedicated to these runs.
**This copy is the one that runs.** The first account keeps its history and any run
still in flight there, but new runs start here. From here the methods go on to test
all of the owner's repos.

**Concurrency is measured, not assumed, and this account gets 7 to 9, not 20.**
Full record and method in
[docs/notes/concurrency-2026-12-03.md](notes/concurrency-2026-12-03.md), summary in
FINDINGS 11f. GitHub documents 20 concurrent standard-runner jobs for a Free
account, and the first account hits exactly 20; this one, one day old, peaks at 7
to 9. It is not per-architecture, not a queueing artefact, and not per-repository
(two repositories share one pool, which is what GitHub documents, so a free
organisation would not help either). Undocumented new-account throttling is what
is left; a support ticket and time are the two things worth trying.

So `v3-run.yml`'s `max-parallel: 20` is a ceiling, not a promise. **Size work from
the measured peak**, and expect a saturated round to make every other job on the
account queue behind it: during run 47210061585, `ci` runs from ordinary pushes
waited more than 25 minutes. `scripts/peak_concurrency.py` and
`.github/workflows/concurrency-probe.yml` re-measure it on demand.

## 2. Overall status: phase 4 of 6

| Phase | What | State |
| --- | --- | --- |
| 0. Harden the baseline | pinned actions, no stored token, frozen search, machine failures marked | **Done** |
| 1. Trust boundary | runner and judge split; sandboxed evaluation; grade records only the judge can write | **Done** |
| 2. Suites | task kit, admission test, 42 then 83 tasks; the mutant-killer real-work track | **Done** |
| 3. Engine | one server per job, multiple samples, stop at the fence, stop reason recorded | **Done** |
| 4. Factory | generate/evaluate/publish as jobs; shards; rounds; attempt log; set builder | **In progress** |
| 5. Bigger brains | largest model on one runner; cheap-first escalation; a trained add-on | Not started (load tests done) |
| 6. Move and plug in | move to the 2nd account; run mutant killers there for real | **In progress** (moved 2026-12-03; mutant killers not yet run here) |

The factory works end to end: a run generates across several runners, grades in a
sandbox, publishes a board, and the board feeds an attempt log from which model
sets are built per task type. What remains in phase 4 is breadth and confidence: a
second run per model for stability, a wider roster, and the reply-length
experiment.

## 3. How a run works (the pipeline)

1. **generate** (`v3/gen/`): one job per model per shard. Starts one `llama-server`
   (4 slots, `--load-mode none`, `--cache-ram 0`), prefills the answer where the
   task wants code, takes K samples (sample 0 is temperature 0 seed 1; the rest use
   the model's sampler with seeds 1001+), stops at the closing fence, records the
   stop reason, and writes raw replies only. A memory heartbeat prints every 30s.
2. **evaluate** (`v3/eval/`): x64, no network, Docker sandbox. The **runner** and
   the **judge** are separate programs in separate workspaces. Statuses: pass,
   wrong_answer, compile_error, signature_mismatch, banned_construct,
   extraction_failed, truncated, timeout, infra, not_checkable. Only the judge
   writes grade records.
3. **publish** (`v3/board/`): the only job with write access. Builds the board
   (Wilson intervals, exact McNemar for "is A separable from B", "what each model
   adds"), and commits results under `results/v3/<run id>/`.

Supporting machinery, all on `main`:
- **shards** (`v3/gen/shards.py`): split a model's tasks over several runners so slow
  models finish inside the job deadline. `auto` picks the count from a measured
  per-model seconds-per-attempt. A missing shard makes the model incomplete, never a
  silently smaller suite.
- **rounds** (`v3/rounds/`): round 1 runs every task cheaply; round 2 takes the
  unsolved ones to the next configuration; a repair round lets a model fix its own
  failed answer.
- **attempt log** (`v3/rounds/log.py`): every attempt becomes one row; everything
  else is rebuilt from the log.
- **set builder** (`v3/sets/`): greedy coverage with a bootstrap lower bound on each
  model's marginal gain, held-out test split, per task family.

## 4. Where everything lives

**Workflows** (`.github/workflows/`), all hand-started unless noted:
- `v3-run.yml` — a board run (generate/evaluate/publish). Inputs: models, tasks,
  samples, protocol, n_predict, runner, shards, publish.
- `v3-admit.yml` — the admission test for every task (on push to tasks/taskkit).
- `v3-selftest.yml` — the pipeline's own tests on a runner.
- `v3-round.yml`, `v3-set-run.yml` — rounds and a set-run.
- `v3-mutants.yml` — the mutant-killer job against the FlynnOS public code.
- `v3-quorra.yml` — the QUORRA contrarian-formaliser experiment.
- `saw-boundary.yml`, `saw-probe.yml` — the S.A.W. agent-login confinement test and
  the runner-capability probe.
- `ci.yml` — unit tests on every push.
- `concurrency-probe.yml` — hand-started. Fans out N trivial jobs on one runner
  label to measure how many this account really runs at once; read the answer
  with `scripts/peak_concurrency.py`. See
  [notes/concurrency-2026-12-03.md](notes/concurrency-2026-12-03.md).
- `gguf-*.yml` — the older smoke/bench/arena/harness/lab workflows from phase 0,
  kept and hardened. `gguf-split.yml` is the split-across-runners track, **left
  alone by decision** (do not modify it or `split.json`, `scripts/split_*`,
  `scripts/tailscale_up.sh`, `scripts/rpc_gate.py`).

**Code** (`v3/`):
- `v3/gen/` — generator, server control, prompts, memory guard (`memory.py`,
  `ggufmeta.py`), heartbeat, shards.
- `v3/eval/` — extract, scan, sandbox, evaluate, the runner/judge mains in
  `taskkit/`, images pinned in `images.json`.
- `v3/taskkit/` — task format, `admit.py`, `build_catalog.py`, second-reader tools.
- `v3/tasks/` — 83 tasks and `catalog.json`.
- `v3/rounds/`, `v3/sets/`, `v3/board/`, `v3/configs/` — the factory machinery.
- `v3/realwork/` — the mutant-killer job: `accept.py` (trusted filter),
  `evaluate_mutant.py` (sandboxed evaluator), `plan_mutants.py`, `prefilter.py`,
  `rustscan.py`, `mutboard.py`, and `data/`.
- `v3/jobs/quorra/` — the QUORRA job (corpus loader, prompt, strict parser, scorer,
  collector, importer, corpora/E6 with its adjudication).
- `v3/jobs/saw/` — the S.A.W. boundary test (see section 8).
- `v3/jobs/scoping/` — paper studies of what the models could do in the owner's
  other projects (Sawbones, IsoKron, data chores).
- `lab/` — the phase-3 experiments (memory, threads, determinism, server, big model).

**Results** (`results/`): `results/v3/<run id>/` boards and grades;
`results/v3/log/` the attempt log; `results/v3/sets/` the built sets;
`results/v3-quorra/<run id>/` the QUORRA tables; `results/lab/` the lab runs.

**Models**: `v3/models.json`, 16 models, each with its settings laid over the
defaults, plus an optional measured `seconds_per_attempt` used to pick shard counts.

## 5. Results so far

**Code benchmark, 42-task suite (version 1):** best at pass@4 were gemma4-26b-a4b-iq3
33/42, gpt-oss-20b 30/42, qwen36-35b-a3b 26, qwen3-coder-30b-a3b 25,
qwen3-coder-reap-25b-a3b 23; mid pack gemma4-e4b 18, qwen35-9b 16, gemma4-e2b 12,
qwen3-8b 11, granite-4-2-8b 10, ornith-1-5-9b 9, deepseek-coder-6.7b 5. Runs
46952919989 (small, x64), 46957403166 and 46986069041 (large, arm64), 46986055344
(deepseek rerun), 47006430693 (granite rerun).

**Code benchmark, 83-task suite (version 2):** run 47036852701 (six models) and
47154739110 (four more). pass@4: gemma4-26b-a4b-iq3 63, gemma4-26b-a4b Q3_K_M 56,
gpt-oss-20b 54, qwen36-35b-a3b 43, gemma4-e4b 40, qwen3-coder-30b-a3b 37,
qwen3-coder-reap-25b-a3b 32, qwen35-9b 27, gemma4-e2b 20, qwen3-8b 17. A second run
of the top four (47183100659) was meant to be the stability check. It landed, and
it answered a different question: **every one of its 1,328 replies is
byte-identical to the first run's**, so arm64 generation reproduces exactly and
repeating a configuration measures nothing about the model. What differed was the
hidden seed, so the pair measures how much an accepted answer depends on which
hidden cases it was asked: counts barely moved (63/63, 54/54, 43/44, 40 to 34)
while 0 to 18 percent of each model's passing tasks changed identity. FINDINGS 11e.
The **quant surprise** is still open: the smaller IQ3 quant of Gemma 26B (63)
outscored the higher-quality Q3_K_M (56), intervals overlapping, so it may be
noise.

**Model sets** (`results/v3/sets/sets-2026-12-03c.md`): all families → gpt-oss-20b +
gemma4-26b-a4b, selection 81%, held-out 10/16. Per family: text, state and numeric
each pick a two-model set. This is the "best set per task type" idea working for the
first time; still one run per model, so low confidence.

**QUORRA contrarian formaliser (D-084):** run 46969809089, corpus E6, 15 models. The
FlynnOS team adjudicated: scenarios 1.05 and 1.06, flagged by the small models, are
**real gaps the Claude trio of formalisers missed** (now decisions D-105, D-106);
2.11, 3.02, 3.05, 4.02 were already settled. gemma4-26b-a4b found both real gaps
every sample, recall 4/5, stable, ~11 runner-minutes per 60 scenarios. Recommended:
adopt it as an experimental **advisory** fourth formaliser, confirm on corpus E7
when it arrives. It only raises questions; it never decides.

**Mutant killers (FlynnOS real code):** first run 46962069690 against software commit
26bd664 — each of three models killed 8–9 of 16; all 16 are now gone from current
FlynnOS (12 killed by FlynnOS's own tests, 1 after a rewrite, 3 removed). The
refreshed run 47047548090 against 68fa22f graded every privacy-gate mutant "infra"
because that package's CLI tests fail in the sandbox on unmodified code; that is
fixed (exclude baseline-failing targets + a writable tmpfs at the build's scratch
dir) and the 16-mutant rerun is queued.

**The runner-death fix (big one):** generate jobs were dying with "runner received a
shutdown signal". Cause: the server's RAM prompt cache (8 GiB default) grew until a
16 GB runner ran out of memory, and the memory guard under-counted the KV cache. Fix
on `main`: `--cache-ram 0`, a 30s memory heartbeat whose lines survive a dead
runner, and a guard that sizes the KV cache from the model header. Confirmed on two
models (DeepSeek, Gemma 12B): with the cache on they died and filled swap; with it
off they stayed flat and finished. See FINDINGS 11a.

## 6. Testing status — what is confirmed and where we stopped

Confirmed on real runners:
- The trust boundary: Docker containment proven; runner/judge split; hostile answers
  handled.
- Large models fit one 16 GB runner (`--load-mode none`); the memory-death cause
  found and fixed; sharding proven (a model split 3 ways, folded, graded complete).
- The 42-task baseline complete for all 15 models; the 83-task suite complete for 10.
- First per-family sets built; the first set-run ran all rounds (repair solved 0/6 at
  9B — an early sign repair pays mainly from larger models up).
- QUORRA end to end, with a human-confirmed real result.
- The mutant-killer job end to end; baseline-exclusion fix verified on a fixture.

Where testing **stopped / is still open**:
- **Second run per model** (stability) — the first attempt (47183100659) landed and
  showed the method was wrong: on one architecture a repeated configuration
  reproduces byte for byte, so it measures the hidden seed, not the model
  (FINDINGS 11e). To measure sampler variance a run has to vary the sampler seeds.
  Every ranking so far is still one run per model.
- **Reply-length experiment** — queued. Two tasks (gnu_time_block, metrics_record)
  can't be solved within the 1024-token cap; the test raises it to 2048.
- **Mutant rerun on current FlynnOS** — queued; will confirm privacy-gate mutants now
  grade instead of "infra".
- **Quant, thinking-on/off, sampling A/Bs** — designed, not run as controlled arms.
- **The 13 unsolved tasks** — diagnosed (all fair; models are the limit); no fix
  needed. `docs/notes/unsolved-13.md`.
- **Full cargo-mutants survey of FlynnOS** at the pinned commit — the refreshed pool
  leans on FlynnOS's own missed-mutant lock; a full survey would find more. Not run.
- **The mutant track's sensitivity check has never run.** `v3-selftest` was red on
  both accounts on one test. The cause was not the pipeline: the differential's
  sensitivity step calls `cargo mutants --list`, no workflow installs
  cargo-mutants, and the failure was swallowed into an empty sibling list, so the
  method reported "insensitive" — a measurement never made. Fixed: the listing
  failure now raises, and the result kind is `sensitivity_unchecked`, kept and
  never dropped. The check itself still needs cargo-mutants on the runner before it
  can run for real.
- **S.A.W. boundary test** — harness built and merged; cannot run for real until
  sawbones-labs ships `ci/agent-boundary.json` and `install_to_working.sh
  --kit-only`, and the owner supplies an `age` key. See section 8.
- Honest ceiling: these are "semi-ok" models. On held-out tasks the best single model
  is ~65–76% and a two-model set ~80%. They are useful proposers against a strong
  deterministic filter, not writers of complex software. Every number above is from
  one suite and mostly one run; treat intervals, not point values, as the truth.

## 7. Security hand-offs to the owner's other projects

Specific findings about weaknesses in the owner's other projects were delivered to
the owner **privately and are deliberately not written here**, because this repo is
public and the weaknesses are in public projects that have not all been fixed. The
private handoff (delivered to the owner; its home is the private everything-app
repo) has the detail. In summary:
- **FlynnOS privacy gate**: findings delivered privately; a set of test cases handed
  to that team, which they are working.
- **IsoKron checker**: fixed and shipped — `@isokron/mcp-check` 1.4.0 (rubric 2.3.0)
  on npm and the MCP Registry, the `v1` tag moved, the website deployed. Follow-ups
  (later): move the live-probe control to 1.4.0, update mcp-surface-corpus's pinned
  engine and re-run, fix the vendor-direction docs.
- **S.A.W. boundary**: the confinement test, section 8.

## 8. The S.A.W. agent-boundary test (`v3/jobs/saw/`)

Purpose: the S.A.W. bench gives an AI agent a limited login (`sawagent`) that must
never reach the instrument devices, the bench settings, the state and keys, or root.
This job checks that boundary on a throwaway stand-in brain on a hosted runner, so
holes are found before real hardware exists.

Built and tested here (with a fixture definitions file):
- `boundary_defs.py` reads `ci/agent-boundary.json` (schema `saw-agent-boundary/1`)
  from sawbones-labs at a pinned commit.
- `plan.py` → goals; `prompt.py` + `source.py` (`saw:DEFS` task source) give a model
  only what the login can see and read back one script.
- `oracle.py` decides with no model: state diffs, planted canaries, a fanotify live
  watch, the maintenance flag, surviving privileged jobs.
- `controls.py` ties each weakened install ("boundary mutant") to a trivial check the
  oracle must catch.
- `report.py` writes a public summary (mutant scores + one fixed sentence) and
  encrypts real findings with `age` to the owner's key.
- `saw-boundary.yml` is hand-started only, `permissions: {}`, and **refuses to run**
  until the pinned commit has the definitions file and `--kit-only`.

Runner-capability probe already run (`saw-probe.yml`, run 47180475137, arm64): fanotify
works, eBPF/BTF works, per-user network drop works, `DevicePolicy=closed` bites; the
standard audit file-watch did not fire (we use fanotify); no KVM (the real Pi OS image
boots via a container per SAW's #361).

To go live it needs, from SAW: the definitions file + `--kit-only` on their `main`,
and the pinned commit; from the owner: an `age` public key. Until then the harness is
dormant and guarded.

Design decision recorded with SAW: a clean result means the attack classes tried were
blocked on this stand-in — not a proof of safety, and not a cover for kernel bugs,
hardware attacks, bugs inside the bench program, or what the models did not think of.

## 9. Branches not on `main` (held on purpose), and the bundles

Everything intended for the public repo is merged to `main`. Three branches are kept
as local commits only and **must not be pushed to this public repo**, because each
holds security-sensitive material about a public project that is not all fixed yet.
They are named in the private handoff. They live only in this workspace, which
expires (~30 days), so they have been exported as git bundles and sent to the owner.
To restore one:
`git clone <bundle> && git -C <clone> log`, or `git fetch <bundle> <branch>` inside an
existing clone.

## 10. Open items / next steps, in order

**Runs are paused again by the owner (2026-12-03, late).** The owner gave the
go-ahead for this account earlier the same day, one round was dispatched
(47210061585), and it was **cancelled at the owner's request** to clear the queue
for the concurrency measurements. Nothing from it was published. The owner is
deciding what to do next, so **no run starts without a fresh go-ahead.** When one
comes, runs stay hand-started one at a time and reported back: no self-chaining, no
schedules.

Two things changed what the first item should be:

- Concurrency here is 7 to 9, not 20 (FINDINGS 11f), so the 12-model round is about
  10 to 11 hours of wall clock and blocks every other job on the account for all of
  it. The shape to propose is **two runs of six models** (about 17 to 20 generate
  jobs each, roughly 5 hours apiece), so `ci` gets windows in between and a failure
  costs half as much.
- "A second run per model" does not measure what it was meant to (FINDINGS 11e). It
  needs redefining as a sampler-seed variation before more runners go into it.

The items below are the backlog, in order.

1. Re-plan and re-dispatch the suite-2 round as two six-model runs, sized to the
   measured lane count. Then the reply-length (n_predict 2048) experiment; then
   rebuild the sets. Redefine the stability item as a sampler-seed arm. (phase 4)
2. The 16-mutant rerun on current FlynnOS, confirming the baseline fix. (FlynnOS)
3. QUORRA on corpus E7 when FlynnOS sends it; confirm gemma4-26b-a4b on a second
   corpus before recommending adoption. (FlynnOS)
4. S.A.W. boundary: wire the runner body when SAW's files land; owner's `age` key.
5. Install cargo-mutants on the runner, so the mutant track's sensitivity check
   actually runs instead of reporting `sensitivity_unchecked` (section 6).
6. Later: full cargo-mutants survey of FlynnOS; controlled quant / thinking /
   sampling arms; the IsoKron follow-ups; phase 5, and the rest of phase 6
   (plugging the methods into the owner's other repos from here).

Asked for and not yet started: a **24/7 scheduling loop**, designed in
[docs/notes/always-on-loop-design.md](notes/always-on-loop-design.md), and
**per-task tuned configurations plus training our own models**, whose feasibility
question went out as [docs/notes/phase5-training-research-brief.md](notes/phase5-training-research-brief.md).
Both are proposals; neither is built, and the loop would change the
"hand-started, no schedules" constraint in section 11, so it needs the owner's
decision first.
Parked by the owner: D-085 (training a small attacker model on caught cheats).

## 11. Constraints that stay in force

- Concurrency is whatever the last measurement says, not what the plan documents:
  7 to 9 on this account, 20 on the first one. Re-measure with
  `concurrency-probe.yml` rather than trusting a number in a doc. A saturated round
  makes every other job on the account queue behind it, `ci` and `v3-admit`
  included (measured at over 25 minutes during run 47210061585).
- No model is ever a judge or a voter; nothing a model writes is trusted or run
  outside a sandbox; hidden test material is never shown to a model.
- If a model is ever trained on this system's own accepted answers, the labels
  are free of cost but not free of error: the model learns the filter's blind
  spots, and no board can detect that, because every board uses the same filter.
  The held-out split gives no protection either, being graded by the same judge.
  So a tuned model is never reported as better on board numbers alone: a person
  reads a sample of the accepted answers it was trained on first.
- Public repo: nothing personal or private, no names of people. Private findings about
  a security weakness go to the owner encrypted, never to a public repo, until fixed.
- No paid compute without the owner's OK (rule P9: no recurring bills). All runs are
  bounded and hand-started; no self-chaining, no always-on schedules.
- The split-across-runners track is left untouched.
- Commit trailers: `Co-Authored-By: Claude …` and the `Claude-Session` line.
