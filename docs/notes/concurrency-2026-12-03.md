# How many jobs do these accounts actually run at once?

Measured 2026-12-03, after the move to the second account. Every number here
comes from a run id, and the method is in `scripts/peak_concurrency.py` and
`.github/workflows/concurrency-probe.yml`.

## Why this was worth measuring

GitHub documents 20 concurrent standard-runner jobs for a Free account. That
figure went into this repo as an assumption: `v3-run.yml`'s generate matrix was
raised to 17 on the first account with the commit message "The account allows 20
concurrent jobs", and `docs/HANDOFF.md` was given the line "has the full 20
concurrent runners" on the day of the move. Neither was ever measured.

The first run on the second account made the gap obvious: run 47210061585 asked
for 39 generate jobs with `max-parallel: 20` and held steady at **6** running
with 33 queued, for over half an hour, with nothing else on the account.

## What the limit is not

Four explanations were tested and all four are wrong.

| Explanation | Test | Result |
| --- | --- | --- |
| It is a per-architecture (arm64) capacity limit | 24 trivial x64 jobs, empty queue, run 47222084761 | **7** — x64 is capped too, and arm64 reached 8 and 9, so arm64 is not the constraint |
| The x64 jobs were only queued behind arm64 ones (FIFO) | Same probe against an empty queue, single architecture | **7** — no queue to sit behind |
| The limit is per repository, so more repositories give more lanes | 24 jobs in `gguf-runner-smoke` (47224813007) and 24 in a second repository at the same time, combined timeline | **9 combined**, the same as either alone. A per-repository pool would predict about 18 |
| The first account's ceiling of 10 was GitHub's | The owner had asked another team to cap at 10 | Self-imposed, so the first account's true ceiling was never shown by those runs |

GitHub's own documentation agrees on the third: the concurrent-job figure is
"on a per billing entity (e.g. user, organization) basis", and arm64 runners in
public repositories draw on the same standard-runner pool. A free organisation
has the same 20 as a free personal account, so moving to one would not help.

## What the limit is

| Account | State | Peak concurrent jobs | Evidence |
| --- | --- | --- | --- |
| the first account | established | **20** | account-wide survey, peak at 2026-11-29T05:40:32Z |
| this account | created 2026-12-03 | **7 to 9** | probes 47222084761 (x64, 7), 47223594734 (arm64, 8), 47224813007 (arm64, 9) |

So the documented 20 is real and reachable: the first account hits it exactly,
which is what hitting a cap looks like. This account does not, on a day when it
was one day old. Nothing in GitHub's documentation describes a lower limit for a
new account, so this is undocumented behaviour. The two things worth doing are a
support ticket (the documentation says GitHub Support will raise a concurrency
limit on request) and waiting, since an age-based throttle would lift on its own.

**Until it does, size work from the measured peak.** `v3-run.yml`'s
`max-parallel: 20` is a ceiling, not a promise, and a saturated round makes every
other job on the account queue behind it: during run 47210061585, `ci` runs
triggered by ordinary pushes waited more than 25 minutes.

## What the first account spends its runners on

An account-wide survey of every repository it owns (57 not archived), over the 14
days to 2026-12-03. Only **three** repositories use Actions at all, and all three
are public.

| Repository | Runs | Jobs that held a runner | Job-hours | Share of time |
| --- | --- | --- | --- | --- |
| `gguf-runner-smoke` | 159 | 527 | **181.1** | 60% |
| `dji-offload` | 620 | 1,843 | 66.7 | 22% |
| `sawbones-labs` | 1,000+ | 2,754 | 51.8 | 17% |

Total: 1,779+ runs, 5,124 jobs, about **300 job-hours** in 14 days.

Heaviest workflows:

| Job-minutes | Jobs | Workflow |
| --- | --- | --- |
| 8,130 | 106 | `gguf-runner-smoke` :: v3 run |
| 2,902 | 821 | `dji-offload` :: ci |
| 1,400 | 1,092 | `sawbones-labs` :: CI |
| 957 | 28 | `gguf-runner-smoke` :: v3 quorra |
| 714 | 818 | `sawbones-labs` :: Bench MVP |
| 689 | 321 | `dji-offload` :: codeql |

The two shapes are opposite. **`v3 run` alone is 45% of the whole account's
Actions time from 106 jobs**, about 77 minutes each. The other two repositories
run thousands of short jobs.

That is the strongest argument for the move being right, whatever this account's
limit turns out to be: taking this work off the first account frees 60% of its
Actions time while removing only a tenth of its jobs, so the other two
repositories reach the full 20 lanes far more often and no longer need a
hand-agreed cap. The irony is only in the timing — the heavy work moved to the
account that currently has the least concurrency.

Two limits on the survey: `sawbones-labs` hit the 1,000-run pagination cap, so
its run count and job-hours are a floor; and a 14-day window hides anything
older.

## How to repeat any of this

```bash
# What did a past run actually achieve? Works on any public repository.
python3 scripts/peak_concurrency.py <run id> [--repo OWNER/NAME] [--prefix generate]

# What will this account give right now? Start it against an empty queue,
# or it measures the queue instead of the limit.
gh workflow run concurrency-probe.yml --ref main -f runner=x64 -f jobs=24 -f seconds=120
python3 scripts/peak_concurrency.py <run id> --prefix probe
```

Two traps, both hit while doing this:

- A cancelled run has `startedAt` and `completedAt` stamped on jobs that only
  ever sat in the queue, so a naive sweep called the cancelled 39-job run a peak
  of 39. Jobs that never held a runner have no steps, which is the test
  `peak_concurrency.py` uses.
- `gh api` with `-f` defaults to POST. The jobs endpoint needs `-X GET`, or every
  lookup fails silently and returns nothing.
