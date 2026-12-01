# Search loop

Models do not interact. A roster is eight independent scores. Trying every combination of a large pool is wasted runner time. One challenger against one incumbent, on the same suite hash, is the whole search.

## Rules

`scripts/roster.py` is the policy. Tests still decide the leaderboard, and a tie on the board stays a tie.

Roster membership, which is a different question ("which eight do we keep"), uses this order:

1. More tasks passed replaces the incumbent.
2. Else more individual tests passed replaces the incumbent.
3. Else, if both generation rates were recorded, a challenger faster by more than 5% replaces the incumbent. `SPEED_MARGIN` is 1.05.
4. Otherwise the incumbent stays. A missing rate never causes a swap.

The slot that gets challenged, when you leave `replace` empty, is the weakest row: fewer tasks, then fewer tests, then slower generation, then model id.

Nothing is swapped until a baseline board for that suite exists (`results/latest` for Python, `results/rust/latest` for Rust). The suite hashes must match. A Python row is never compared to a Rust row.

## How to run it

1. Put the candidate in `pool.json` with the same fields as `models.json` (`id`, `wave`, `family`, `license`, `repo`, `file`). The pool starts empty.
2. Actions → **gguf-search** → Run workflow. `challenger` is the pool id. Leave `replace` empty to pick the weakest, or name a roster id.
3. The run grades only that one model. It writes `results/search/<run-id>/decision.json`. On a strict win it edits `models.json` and moves the incumbent into `pool.json`.
4. It does not start a new full board by itself. Dispatch **gguf-arena** (`all`) when you want `results/latest` to match the new roster.

There is no schedule. A schedule plus an automatic re-dispatch would run until the pool was exhausted, including on a noisy tie. The 5% margin is there so threaded CPU noise does not churn the roster. Read `decision.json` before you trust a swap.

## Moving off this account

The workflows use `GITHUB_TOKEN` only. No secrets. The repo has to stay **public** or the runner drops to 8 GB and the larger GGUFs will not load. `max-parallel` is 8, one runner per model, so a future account with 20 concurrent jobs can run an `all` wave in one batch instead of three. Queued jobs just wait. Do not raise it above the number of models.

Keep every `results/runs/<id>` commit. That directory is the paper, not the latest board.
