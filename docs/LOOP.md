> **Frozen baseline.** This page describes the frozen baseline (the old pool search). It is kept as written so old results stay readable, and it is not updated. The current design is in [ARCHITECTURE.md](ARCHITECTURE.md), section "The frozen baseline", and the model registry in [MODELS.md](MODELS.md). The search workflow stays frozen. Model choice now goes through the v3 board and the roadmap in [ROADMAP.md](ROADMAP.md).
> Status as of 2026-12-02.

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

## A model that does not fit in one runner

`gguf-split` is that run. It is not search, and it does not replace the rung2 board.

`split.json` is the allow-list. The single-runner pool still refuses a file over 8 GiB. The first entry is `qwen25-coder-14b`, the official Q4_K_M at 8.37 GiB. A 16 GB runner can store that file and should not be asked to execute it alone. `Qwen3-Coder-30B-A3B` (17 GiB), `Qwen3.5-27B` (16 GiB), and `Qwen2.5-Coder-32B` (18 GiB) are still out: the primary has to hold the file on disk, and a free runner does not have that much room to spare.

You pick 2, 3, or 4 workers. The split pipe is Tailscale. Every worker and the primary join one tailnet as ephemeral `tag:ci` nodes (`scripts/tailscale_up.sh`, auth key in the `TS_AUTHKEY` repo secret, hostnames `gguf-<run-id>-slot-N` and `gguf-<run-id>-primary`). Each worker runs `ggml-rpc-server` bound to its own tailnet IPv4 on port 50052, never 127.0.0.1 or 0.0.0.0. The tailnet ACL (`tag:ci` to `tag:ci:50052`) is the access control. There is no public tunnel and no token gate on this path. `bore.pub` (its control port is unreachable from these runners) and the free Pinggy relay (it dropped a ~35MB tensor write) are dead ends and are not used. Each worker publishes `100.x.y.z:50052` on `split-live`; the primary waits for them, checks each answers, and sets `LLAMA_RPC` to those addresses. A node logs out when its job ends. The auth key is never written to `split-live`, a job output, or the board. Addresses stay on the `split-live` branch until the run writes `done`, and they are not copied onto the scoreboard.

A send failure is not a model score. After grading, the primary greps the live `results/<model>/<task>/stderr.txt` files for `Failed to connect`, `Remote RPC server crashed`, and `send failed`. Any match, or no stderr files at all, fails the job before rank and publish. Do not retry blindly: read the llama log first. A run only counts if weights finished loading and generation actually started.

The primary downloads the GGUF, sends the weights out with `--rpc` and `-ngl 99`, and grades the suite at temperature 0 and seed 1. The same hidden tests as a one-runner board. Wall time includes the network hop. A slow result is data, not a rank change by itself.

Search still will not pull a split model into the eight.

## Harness

`gguf-harness` is not search and it does not replace a board. `harness-v1` is an interface card plus one cargo repair. `harness-v2` is that repair plus a signature scaffold. Both grade the rung2 tasks and publish under `results/harness/`. A chain from v1 dispatches v2 once. Hidden tests stay out of the repair prompt. Scores do not mix with rust, rung2, or split.

## Moving off this account

The workflows use `GITHUB_TOKEN`, plus `TS_AUTHKEY` for `gguf-split` only (a reusable, ephemeral, pre-approved `tag:ci` Tailscale key, 7 day expiry; ephemeral nodes are metered). The repo has to stay **public** or the runner drops to 8 GB and the larger GGUFs will not load. `max-parallel` is 8, one runner per model, so a future account with 20 concurrent jobs can run an `all` wave in one batch instead of three. Queued jobs just wait. Do not raise it above the number of models.

Keep every `results/runs/<id>` commit. That directory is the paper, not the latest board.
