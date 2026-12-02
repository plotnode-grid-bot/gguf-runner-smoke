# Tasks

Status as of 2026-12-02. The v3 suite has **42 tasks** in `v3/tasks/catalog.json`. Suite hash `d600806e668d` (full hash in the catalog), task kit hash `e52d937bc76a`. Each task has 8 to 14 known-wrong versions (427 in total).

Seven tasks were ported from the frozen baseline suites: `apply_ledger`, `clip_spans`, `grid_walk`, `accept_if_current`, `fnv1a64_hex`, `quote_brackets`, `retry_delay_ms`. The rest were written new for v3.

## What a task is

One directory, `v3/tasks/<id>/`:

| File | Purpose |
| --- | --- |
| `task.json` | `id`, `entry`, `signature`, `family`, `version`, `cases` (about 2,000), `case_timeout_ms` |
| `prompt.md` | What the model reads. Plain prose. It states every rule the tests check, and has one or two worked examples. It has no signature line: the prompt builder adds `signature` |
| `reference.rs` | A correct solution. Standard library only. One public function plus private helpers. It must never panic on any input the driver can make |
| `driver.rs` | Glue: `Input`, `public_examples()`, `edge_cases()`, `random_case(rng)`, `show()`, and `call_candidate` / `call_reference` behind cargo features |
| `wrong/*.rs` | Plausible wrong solutions. Each starts with a `//` comment naming the rule it breaks |

A candidate passes only if it agrees with the reference on the public examples, on the edge cases, and on about 2,000 random inputs from the run's seed. See [ARCHITECTURE.md](ARCHITECTURE.md) for the two programs (runner and judge) that do the comparing.

An example task prompt, `v3/tasks/grid_walk/prompt.md`, states the coordinate system, each step rule, every case that returns `None`, how repeated or out-of-board blocked cells behave, and what an empty move string does. The tests are meant to check only what the prompt says. The second reader is how that is checked.

## The suite by family

Counts in brackets are the number of known-wrong versions for that task. Families are the `family` field of `task.json`. They are fine-grained: there are 26 for 42 tasks.

| Family | Tasks | Task ids (wrong versions) |
| --- | ---: | --- |
| state-collections | 9 | `apply_inventory` (10), `book_slots` (11), `lru_trace` (9), `merge_events` (10), `spiral_order` (11), `stack_machine` (12), `top_k_stable` (10), `undo_redo` (12), `window_dedupe` (11) |
| text-parsing | 8 | `glob_match` (11), `hex_dump_line` (12), `kv_line` (14), `parse_duration` (12), `parse_ipv4` (11), `parse_roman` (13), `split_fields` (10), `unescape` (11) |
| exact-arith | 2 | `add_fractions` (10), `scale_round` (11) |
| arith-bounds | 1 | `retry_delay_ms` (8) |
| bit-ops | 1 | `bit_runs` (10) |
| bits | 1 | `pack_fields` (9) |
| bytes-decode | 1 | `decode_varint` (10) |
| clock-math | 1 | `time_add` (10) |
| closed-form | 1 | `checked_range_sum` (11) |
| expand-limit | 1 | `rle_decode` (9) |
| fixed-point | 1 | `sum_money` (9) |
| format-number | 1 | `to_base` (10) |
| hash | 1 | `fnv1a64_hex` (8) |
| intervals | 1 | `clip_spans` (8) |
| lexer | 1 | `tokenize` (10) |
| parse-apply | 1 | `apply_ledger` (9) |
| parse-order | 1 | `compare_versions` (10) |
| set-ranges | 1 | `interval_difference` (8) |
| simulation | 1 | `ring_ops` (9) |
| stack-eval | 1 | `eval_rpn` (12) |
| state-machine | 1 | `quote_brackets` (9) |
| state-walk | 1 | `grid_walk` (8) |
| text-formatting | 1 | `column_align` (11) |
| text-layout | 1 | `wrap_words` (9) |
| validate | 1 | `luhn_mixed` (11) |
| version-check | 1 | `accept_if_current` (8) |

With 42 tasks, a pass rate is known only to about plus or minus 15 points. The suite is planned to grow to about 120 tasks. See [ROADMAP.md](ROADMAP.md).

## What admission proves

`python3 v3/taskkit/admit.py` (CI: `.github/workflows/v3-admit.yml`). A task is in the suite only if all of this holds:

| Check | What it proves |
| --- | --- |
| The reference agrees with itself on public mode and on hidden mode for seeds 1 to 5, with no panic and no timeout. Two runs with one seed give identical outputs | The reference is sound and the task is deterministic |
| The do-nothing stub (built from the signature) fails hidden mode | Writing nothing scores zero |
| At least 6 wrong versions. Each compiles and fails hidden mode on every seed 1 to 5 | The checker catches the mistakes a model plausibly makes, on every seed |
| At least one wrong version passes public mode | The examples are not the whole test |
| `prompt.md` has no signature line. No edge case is a public example. No edge case's whole input is quoted in the prompt | Hidden cases stay hidden. Bare constants from the rules (limits, bounds) are allowed |
| The reference and wrong versions use no `unsafe`, files, environment, processes, network, threads, include macros, or attributes beyond a short allowed list | Task code is held to the same rules as candidates |

Warnings, not failures: a wrong version that no edge case catches and that fails fewer than 5 random cases per 2,000; one output that covers more than 60% of random cases; a hidden run slower than 2 seconds.

Admission does **not** prove the prose is clear, or that every rule in the reference is in the prose, or that the generator reaches every rule. Those are checked by people (below).

## What the second reader does

Admission is mechanical. The second reader is not. A reader who has not seen `reference.rs` or the `wrong/` files reads only `prompt.md` and the signature, and writes a solution without asking questions. Then the solution is run through the checker.

- If it passes, the prose was enough.
- If it fails, the prose left a choice open (an empty input, a value at the limit, a repeated item, a character outside ASCII). The fix is to state the choice in the prose, rebuild the catalog, and keep the reference.

Per the planning notes, an independent second reader solved all 42 tasks from the prose alone on the first try and one unclear sentence was fixed (the `kv_line` task; see the commit "Second-reader review: kv_line prose fix"). That reading itself is not in the repo, only the fix.

## How to write a task

The full guide and the checklist are in [../v3/taskkit/README.md](../v3/taskkit/README.md). The steps, shortened:

1. **One skill per task.** Look at the families above and do something different. Change the rules of a famous problem so a memorised answer fails.
2. **Write `reference.rs` first.** 15 to 40 lines. Use checked or saturating arithmetic where a value can grow, so it never panics.
3. **Write `prompt.md`.** Short sentences. State every rule, each boundary (is the limit itself allowed?), each overflow rule, what counts as a separator, and what empty input does. Give one or two examples. No signature line.
4. **Write `driver.rs`.** `public_examples()` holds exactly the prompt's examples. `edge_cases()` holds the inputs most likely to catch a slip. `random_case()` must reach every rule: small ranges, values aimed at limits, inputs that are mostly valid with one defect.
5. **Write the wrong versions.** Each breaks one rule the way a model would: off by one, `str::parse` accepting `+3`, an unchecked subtraction at zero, a forgotten overflow rule, a missing sort. Add one nearly right version that breaks only a rare rule. Look at stored model answers under `results/` for real mistakes. Never delete a wrong version to get a pass.
6. **Admit it:** `python3 v3/taskkit/admit.py <id>`, then on a real runner with `v3-admit.yml`.
7. **Second reader**, then `python3 v3/taskkit/build_catalog.py`.

Output must be deterministic: no hash-map iteration order, no time, no addresses. The commands for each step are in [RUNBOOK.md](RUNBOOK.md#add-a-task).

## The real-work track

Besides puzzles, the plan includes tasks from real code: writing a unit test that kills a mutant of a function in a public Rust workspace (the target project). The survey, the extractor and the mechanical acceptance check are in [../v3/realwork/README.md](../v3/realwork/README.md). No such task is in the catalog yet. See [ROADMAP.md](ROADMAP.md).
