# Design: a scheduling loop that runs when there is work

Written 2026-12-03 at the owner's request. **A proposal. Nothing here is built**,
and it would change a constraint in `docs/HANDOFF.md` section 11, so it needs the
owner's decision before any of it lands.

The ask: keep the runners busy around the clock when there is real work, across
this repo and the owner's other projects, and gather data as it goes that makes
the models and the configurations better.

## What it changes, and why the old rule was right

Two places forbid exactly this. HANDOFF section 11: "All runs are bounded and
hand-started; no self-chaining, no always-on schedules." And `docs/LOOP.md`, which
is blunter and more useful:

> There is no clock. A schedule plus a chain would keep spending runners after you
> stopped looking. The budget is the brake.

That is not an argument against a clock. It is an argument against a clock without
a brake. The hand-start was never the safety property; it was a cheap stand-in for
one, because a person clicking a button is a person who has just decided the run is
worth doing. So the design keeps every brake and replaces only the click. Three
things have to become mechanical for that trade to be honest: **is there work**,
**is this run new**, and **how do I stop it**.

## Mechanism: what the free tier actually gives

| Fact | Value | Consequence |
| --- | --- | --- |
| Minutes, public repo, standard runners | unlimited, free | No recurring bill, so rule P9 needs no exception. Cost is measured in signal, not money |
| Self-dispatch on `github.token` | **works** | Continuation needs no stored credential at all |
| `schedule:` cron | 5 minute floor | Fine as the clock. Offset off the hour; GitHub deprioritises `:00` |
| Cron auto-disable | 60 days idle | The loop's own publish commits reset it, so it sustains its own trigger while producing. A stalled loop stays stalled silently, so the gate must report its own idleness |
| Concurrent jobs | **7 to 9 here** | See [concurrency-2026-12-03.md](concurrency-2026-12-03.md). Read lane count from measurement, never from a constant |
| `GITHUB_TOKEN` REST limit | 1,000/hr/repo | A 30-minute tick making under 10 calls uses about 480/day |
| Artifact retention | 30 days | Anything to learn from must be committed, not left in an artifact |

The self-dispatch fact is the valuable one and it was checked, not assumed.
`gguf-search.yml` already chains itself through
`POST /actions/workflows/.../dispatches` with `GH_TOKEN: ${{ github.token }}`, and
the run history proves it fires: 46792073679 then 46792577278 then 46793730374,
each starting within seconds of the previous finishing, with the budget
decrementing 3, 2, 1 in the dispatch payload. So the loop needs **no PAT and no
GitHub App**, and phase 0's "no stored token" hardening survives.

## Shape: one dispatcher, several consumers

One new workflow, `loop-tick.yml`, that decides and dispatches but never generates
or grades. Every existing workflow stays exactly as it is, hand-startable and
unaware of the loop, so the loop can be switched off and the system still works.

- `on: schedule` every 30 minutes, offset off the hour, plus `workflow_dispatch`.
- A `gate` job, one runner, about a minute, `contents: read`, no model: reads the
  committed state and the attempt log, decides whether work exists, and emits one
  decision. No work, no dispatch, one job-minute spent.
- A `dispatch` step that posts to the chosen workflow's `/dispatches` with
  `github.token`.
- `concurrency: loop`, `cancel-in-progress: false`, so ticks never stack.
- State in `loop/state.json`, committed on `main`: per-project cursors, a budget
  ledger, the last decision and its reason, and an `enabled` flag. Committed rather
  than cached, because a loop whose state cannot be read in a diff cannot be
  audited.

One dispatcher rather than each workflow chaining itself, because several projects
compete for a handful of lanes and priority is a decision the owner has already
made: `docs/ROADMAP.md` records "our own tests first, then the target project, then
other projects". Encoding that in one gate keeps the loop from drifting off it.

## Detecting actual work

Each signal is deterministic, costs at most a couple of API calls, and never runs
anything a model wrote.

| Source | What counts as new work | How the gate sees it |
| --- | --- | --- |
| This repo (priority 1) | A configuration-by-family cell with fewer than N complete runs; a task no configuration has solved; a registry model with no board; a newly admitted task; a head-to-head arm never run | Local computation over `results/v3/log/*.jsonl`, `catalog.json` and `models.json`. Zero API calls. The matrix of what is missing **is** the work queue |
| The target project (priority 2) | New commit on the pinned branch, so the survivor list moves; a new QUORRA corpus; a target that graded `infra` now building clean | One commit-cursor call plus a path check |
| S.A.W. (priority 3) | New commit on the safety crates; and the thing the harness is actually waiting for: `ci/agent-boundary.json` plus `--kit-only` appearing | Commit cursor plus two path checks |
| IsoKron (priority 3) | A new checker or rubric release; the pinned corpus engine moving | npm version read plus a commit cursor |

Under ten calls a tick. And note what row one means: **this repo always has work**,
because the configuration-by-family matrix is nowhere near full. That is the honest
answer to "how do we keep it busy" — not by inventing jobs, but because the
measurement programme the roadmap already describes has barely been started.

## The brakes that replace the click

1. **Work gate.** No work, no run.
2. **Novelty rule.** Never dispatch a run whose (suite hash, evaluator hash,
   configuration, task set) already has N complete runs. This is the anti-noise
   brake and the one worth arguing hardest for: lanes producing boards forever are
   worthless if they re-measure the same cell. It is what turns uptime into a
   shrinking interval.
3. **Budget ledger.** Runner-minutes per project per UTC day, capped, in
   `loop/state.json`. Minutes are free, so this is not about money; it forces the
   loop to spend scarce lanes on the highest-value missing cell and leaves lanes for
   hand-started work.
4. **Kill switch.** `enabled: false` in `loop/state.json`, a one-line commit.
   Backed by disabling the schedule. The gate also refuses when a run of the target
   workflow is already in flight.
5. **Health gate.** Refuse to dispatch unless `v3-selftest` has passed on `main`
   within N days, and park a target after three consecutive `infra` failures. An
   always-on loop on a broken evaluator manufactures bad data faster than anyone can
   read it — and `v3-selftest` was in fact red on both accounts until 2026-12-03,
   which is exactly the case this brake exists for.

## Rollout, in this order

1. Fix the log gaps and add the cheap fields. **Done 2026-12-03**: `v3-run.yml`
   commits the attempt log, and the rows carry `rustc_codes`, `first_fail_index`,
   `fail_cases` and `task_subfamily`.
2. Get `v3-selftest` green. **Done 2026-12-03** (the prefilter's
   `sensitivity_unchecked` fix).
3. `loop/state.json` and the kill switch, reading nothing yet. Lands the audit
   surface before the thing it audits.
4. The gate in **watch-only** mode: it decides and reports, dispatches nothing. Run
   it a day and read the decisions it would have made. This mirrors the owner's own
   shadow-mode ruling for new checks elsewhere, and it is the cheapest way to find
   out the gate is wrong.
5. Enable dispatch for **this repo only**, priority 1 work. No other project can be
   affected and it is the highest-value data.
6. Add task shape selection (the catalog's `subfamily`, now recorded in the log) and
   rebuild sets per shape.
7. Add the external targets behind the same gate, in the owner's stated order.
8. Corpus builder, then the first training arm — subject to the research brief.

## Risks worth stating

- **Noise at scale.** The failure mode is not a bill, it is a results directory
  nobody can read. The novelty rule is the only thing between 24/7 operation and an
  expensive way to keep a datacentre warm. If it is ever weakened, switch the loop
  off instead.
- **Silent cron decay.** Sixty idle days disables the schedule. The loop's own
  commits prevent it while it works, but a stalled loop stays stalled quietly.
- **The public repo is the database.** Everything gathered is public, and the loop
  touches projects whose weaknesses are not all fixed. The gate must be able to
  dispatch a run and record a run id, and must never be able to write a finding.
- **Training on our own labels** teaches the model the filter's blind spots, and no
  board can detect that because every board uses the same filter. Recorded as a
  constraint in section 11 of the handoff.
