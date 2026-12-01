# Suites

The Python suite is the baseline. Do not replace it. The eight-model Python run is the first comparable board. If those eight tie, that is a result about these five tasks, not a reason to throw the board away. Harder tasks are a new suite with a new hash.

## python (suite hash covers `tasks/catalog.json` and `tasks/tests/*.py`)

Five small functions: stable dedupe, clamp, key/value parse, capped exponential backoff, bracket matching. Hidden unittest. This is the same idea as HumanEval (spec in, tests hidden, pass or fail) on original tasks, so a model cannot win by reciting a famous benchmark. It is not SWE-bench: there is no repository, no patch, and no 2048-token budget for a real codebase.

A task the model cannot finish inside 512 new tokens is a failed task (`no-code` or a test failure). That cap is part of the measurement.

## rust (separate hash, `results/rust/latest`)

Four functions shaped like GRID, still small enough for a 4-core runner. Standard library only. `cargo test` is the judge. References live in `tasks/rust/reference/` and `scripts/test_rust_refs.py` checks them without a model.

| Task | What it stands in for |
| --- | --- |
| `fnv1a64_hex` | A tiny stand-in for the hash a ledger step has to get exactly right. FNV-1a 64, not a cryptographic claim. |
| `accept_if_current` | The optimistic version check: a command applies only when `base == current`, and overflow refuses. |
| `quote_brackets` | A harsher parser than the Python bracket task. Quotes hide brackets. A backslash escapes one character. |
| `retry_delay_ms` | Outbox backoff, including a shift that must not overflow a `u32`. |

Dispatch **gguf-arena** with suite `rust` after the Python eight-model board is in `results/runs/`. Rust does not overwrite `results/latest`.

These tasks are not the kernel and they are not a proof. They are a filter for "can this GGUF write a small pure function we would actually want in a Rust core." A model that passes Python and fails Rust is a different result from one that fails both, and the paper should show that split.

## What not to add yet

SWE-bench does not fit a 2048 context and a 512-token answer on CPU. HumanEval's 164 public problems are a different experiment (memorization, a day of runners) and are not required to rank these eight. A vote is still optional and still does not pick the winner. On the Rust suite the vote input is ignored, because the ballots are built from the Python catalog.
