# Search loop

Models do not interact. A roster is eight independent scores. Trying every combination of a large pool is wasted runner time. One challenger against one incumbent, on the same suite hash, is the whole search.

`pool.json` is the allow-list: every GGUF search is allowed to download, in try order. It is a menu of about 40 single-runner models, not the eight on the board. `models.json` is those eight. A model has to be in the pool before a workflow will fetch it. The default click still tries 3, not the whole menu. Set `budget` up to 40 when you want a longer walk. One model runs at a time either way.

## Rules

`scripts/roster.py` is the policy. Tests still decide the leaderboard, and a tie on the board stays a tie.

Roster membership, which is a different question ("which eight do we keep"), uses this order:

1. More tasks passed replaces the incumbent.
2. Else more individual tests passed replaces the incumbent.
3. Else, if both generation rates were recorded, a challenger faster by more than 5% replaces the incumbent. `SPEED_MARGIN` is 1.05.
4. Otherwise the incumbent stays. A missing rate never causes a swap.

The slot that gets challenged, when you leave `replace` empty, is the weakest row: fewer tasks, then fewer tests, then slower generation, then model id.

Nothing is swapped until a baseline board for that suite exists (`results/latest` for Python, `results/rust/latest` for Rust). The suite hashes must match. A Python row is never compared to a Rust row.

On a win, the incumbent moves to the end of `pool.json` and is not tried again on this suite hash. The challenger's grades replace that one row in the suite board. The other seven rows are not re-run. `results/search/<run-id>/decision.json` records the reason either way.

## How far the automation goes

Actions → **gguf-search**. Leave `challenger` empty. The default suite is Rust, `chain` is on, and `budget` is 3. That run grades the next pool id, publishes the decision, and dispatches the next id with the budget decremented. It stops when the budget hits 0, the pool has no untried id, or the suite hash no longer matches the board. The cap is 40 even if you type a larger budget. The default stays 3 so a click does not walk the whole menu.

One click does not try every subset of eight, and it does not start a second suite. Arena, bench, and search pushes share a lock so two commits cannot race on `main`. A failed download or an empty grade is a rejection, not a crash of the chain, so one bad file does not freeze the rest of the pool.

There is no clock. A schedule plus a chain would keep spending runners after you stopped looking. The budget is the brake.

If the dispatch call is rejected, the decision is already committed. Run the workflow again. The next untried id is still the next one.

## Not yet: a model that does not fit in one runner

The current tasks do not justify it. On Rust, `qwen35-9b` already passes every test, so a larger model cannot raise the rank. It can only cost more. Do this after the single-runner menu has been tried on a suite where those eight are short of a sweep.

The shape, when that suite exists:

- One GGUF, split with llama.cpp RPC across two or more `ubuntu-latest` jobs, not eight copies of one model.
- Same suite hash, temperature 0, seed 1, so the row is comparable to the single-runner board.
- Kept out of `pool.json` because the file itself does not fit the one-runner cap, or it is the class that should wait: `Qwen2.5-Coder-14B` Q4_K_M is 8.4 GiB, `Qwen3-14B` Q4_K_M is 8.4 GiB, `Qwen3-Coder-30B-A3B` Q4_K_M is 17 GiB, and `Qwen3-Coder-Next` Q4_K_M is 45 GiB. Search refuses a file over 8 GiB.

`gemma3-12b` is in the pool. The file is 6.8 GiB, under the cap, and it is the largest single-runner entry. It may sit close to the 16 GB ceiling. If the runner kills it, that is a rejection and the walk continues. It is not the multi-runner split.

## Moving off this account

The workflows use `GITHUB_TOKEN` only. No secrets. The repo has to stay **public** or the runner drops to 8 GB and the larger GGUFs will not load. `max-parallel` is 8, one runner per model, so a future account with 20 concurrent jobs can run an `all` wave in one batch instead of three. Queued jobs just wait. Do not raise it above the number of models.

Keep every `results/runs/<id>` commit. That directory is the paper, not the latest board.
