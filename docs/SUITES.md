> **Frozen baseline.** This page describes the frozen baseline (the Python, Rust, rung2 and harness suites). It is kept as written so old results stay readable, and it is not updated. The current design is in [TASKS.md](TASKS.md), which describes the v3 task suite that replaces these.
> Status as of 2026-12-02.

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

## rung2 (separate hash, `results/rung2/latest`)

The next step up. The Rust suite stays as it is. `qwen35-9b` already passes every Rust test, so that board cannot show a higher cap.

Three functions, still one public function each, still inside the 512-token answer budget:

| Task | What is harder than the Rust suite |
| --- | --- |
| `grid_walk` | A bounded walk. One bad step, one blocked cell, or one illegal character fails the whole walk. |
| `apply_ledger` | The version check from `accept_if_current`, plus a strict parser, applied to a sequence. One bad line fails the ledger. |
| `clip_spans` | Inclusive ranges with three rules that are easy to mix up: drop inverted ends, clip to a limit, and merge overlaps but not ranges that merely touch. |

A probe run is wave `probe`: `qwen35-9b` (current best), `ornith-1-5-9b` (one miss on Rust), and `yi-coder-9b` (weakest seat on Rust). Three is enough to decide whether this rung is too low. It is not enough to report a failure percentage. That takes the full eight.

- All three pass every task: this rung is below the cap. Add a harder suite. Do not replace this one.
- The best model drops a task: stay here and run all eight before climbing.
- All three fail every task: this rung is past the cap, or past the 512-token answer budget. Step back one.

## Campaign score

A video-game unlock is the wrong way to run the models and a useful way to read them.

What breaks if a miss skips the rest: the run saves minutes and loses the only comparison that matters. A model that dies on a format error at level 1 never shows whether it could do level 6. A model that fails fast also looks "quicker" if the clock stops there. Speed would then crown the small model that gives up.

What we keep: levels are a frozen, ordered catalog. `level` is an integer on each task. The whole list is hashed with the suite. One model, one job, every level, same as the other suites. The report adds two numbers:

- **Depth.** How far it got from level 1 without a miss.
- **Peak.** The hardest level it cleared, holes allowed.

The first break records the error class already in the grade: `no-code`, `compile`, `timeout`, or a partial test count. There is no second turn in this score. A repair turn is a different protocol (`harness-v1`, `harness-v2`) with its own suite hash.

Depth does not change the winner. The rank stays tasks passed, then tests passed. A campaign section is omitted unless every task in the catalog has a `level`. Python, Rust, and rung2 do not, so their boards stay as they are. A repair loop is not a campaign. It is `harness-v1` or `harness-v2`.

## What not to add yet

SWE-bench does not fit a 2048 context and a 512-token answer on CPU. HumanEval's 164 public problems are a different experiment (memorization, a day of runners) and are not required to rank these eight. A vote is still optional and still does not pick the winner. On the Rust suite the vote input is ignored, because the ballots are built from the Python catalog.

## harness-v1 and harness-v2 (separate hashes, `results/harness/`)

Same three rung2 tasks, same hidden tests, temperature 0, seed 1, 512 new tokens. The rung2 board is not edited. Dispatch **gguf-harness**.

`harness-v1` changes the system prompt. The entry must be public. Borrowed strings stay `&str`, borrowed pairs stay a slice, and success-or-none stays `Option`. If that reply fails a signature check, there is one repair turn. The compiler builds the model file plus `tasks/harness/stubs/`, which only names the public types. It does not compile `tasks/rung2/tests/`. A diagnostic that mentions those tests is withheld, not shown to the model. The rank is the second reply when a repair ran, and the cell shows `before → after`.

`harness-v2` is the same repair, plus a scaffold. The harness writes the `pub fn` header from `tasks/harness/signatures.json`. The model writes the body. That header is the interface the tests import. It is not a hidden assertion.

Do not compare either hash to rust, rung2, or split.
