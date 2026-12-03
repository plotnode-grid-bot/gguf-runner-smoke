# Tasks

Status as of 2026-12-02. The v3 suite (suite version 2) has **83 tasks** in `v3/tasks/catalog.json`: 32 text, 22 numeric, 29 state. Suite hash `8d97b88bce89` (full hash in the catalog), task kit hash `e52d937bc76a`. Each task has 8 to 14 known-wrong versions (888 in total). All 83 pass admission.

Seven tasks were ported from the frozen baseline suites: `apply_ledger`, `clip_spans`, `grid_walk`, `accept_if_current`, `fnv1a64_hex`, `quote_brackets`, `retry_delay_ms`. The rest were written new for v3. Version 2 added 38 tasks net: 39 new tasks from the second authoring round and six log and record parsing tasks, less `parse_ipv4` and three tasks that did not measure what the suite is for (below). The first boards (42 tasks) ran on version 1, which still held `parse_ipv4`.

## What a task is

One directory, `v3/tasks/<id>/`:

| File | Purpose |
| --- | --- |
| `task.json` | `id`, `entry`, `signature`, `family`, `subfamily`, `version`, `cases` (about 2,000), `case_timeout_ms` |
| `prompt.md` | What the model reads. Plain prose. It states every rule the tests check, and has one or two worked examples. It has no signature line: the prompt builder adds `signature` |
| `reference.rs` | A correct solution. Standard library only. One public function plus private helpers. It must never panic on any input the driver can make |
| `driver.rs` | Glue: `Input`, `public_examples()`, `edge_cases()`, `random_case(rng)`, `show()`, and `call_candidate` / `call_reference` behind cargo features |
| `wrong/*.rs` | Plausible wrong solutions. Each starts with a `//` comment naming the rule it breaks |

A candidate passes only if it agrees with the reference on the public examples, on the edge cases, and on about 2,000 random inputs from the run's seed. See [ARCHITECTURE.md](ARCHITECTURE.md) for the two programs (runner and judge) that do the comparing.

An example task prompt, `v3/tasks/grid_walk/prompt.md`, states the coordinate system, each step rule, every case that returns `None`, how repeated or out-of-board blocked cells behave, and what an empty move string does. The tests are meant to check only what the prompt says. The second reader is how that is checked.

## The suite by family

Every task has a `family` (one of `text`, `numeric`, `state`) and a non-empty `subfamily`, a free-form finer label. `build_catalog.py` rejects anything else. Counts in brackets are the number of known-wrong versions for that task.

| Family | Subfamily | Tasks | Task ids (wrong versions) |
| --- | --- | ---: | --- |
| text | bytes-decode | 1 | `decode_base32` (12) |
| text | expand-limit | 1 | `rle_decode` (9) |
| text | json-record | 1 | `metrics_record` (12) |
| text | lexer | 1 | `tokenize` (10) |
| text | log-block | 1 | `gnu_time_block` (12) |
| text | log-line | 3 | `llama_timing_line` (11), `proc_mem_line` (11), `rustc_diag_header` (14) |
| text | parse-order | 1 | `compare_versions` (10) |
| text | table-row | 1 | `batched_bench_row` (11) |
| text | text-formatting | 3 | `column_align` (11), `mask_secret` (14), `title_case` (12) |
| text | text-layout | 1 | `wrap_words` (9) |
| text | text-ordering | 1 | `compare_natural` (14) |
| text | text-parsing | 16 | `expand_ranges` (13), `find_balanced` (13), `glob_match` (11), `hex_dump_line` (12), `join_path` (12), `kv_line` (14), `parse_cidr` (10), `parse_cron_field` (14), `parse_duration` (12), `parse_query` (12), `parse_roman` (13), `parse_semver` (13), `parse_size` (13), `split_fields` (10), `strip_comments` (13), `unescape` (11) |
| text | validate | 1 | `luhn_mixed` (11) |
| numeric | arith-bounds | 3 | `floor_mean_stats` (10), `retry_delay_ms` (8), `round_to_multiple` (10) |
| numeric | bit-ops | 1 | `bit_runs` (10) |
| numeric | bits | 6 | `crc8_bits` (10), `digit_sum_base` (9), `gray_code` (10), `pack_fields` (9), `pack_rgb565` (11), `popcount_ranges` (10) |
| numeric | bytes-decode | 1 | `decode_varint` (10) |
| numeric | clock-math | 2 | `days_between` (10), `time_add` (10) |
| numeric | closed-form | 1 | `checked_range_sum` (11) |
| numeric | exact-arith | 3 | `add_fractions` (10), `mod_pow_checked` (9), `scale_round` (11) |
| numeric | fixed-point | 3 | `fixed_mul` (11), `interp_table` (11), `sum_money` (9) |
| numeric | format-number | 1 | `to_base` (10) |
| numeric | hash | 1 | `fnv1a64_hex` (8) |
| state | intervals | 1 | `clip_spans` (8) |
| state | parse-apply | 1 | `apply_ledger` (9) |
| state | set-ranges | 1 | `interval_difference` (8) |
| state | simulation | 1 | `ring_ops` (9) |
| state | stack-eval | 1 | `eval_rpn` (12) |
| state | state-collections | 21 | `apply_inventory` (10), `bank_transfers` (10), `book_slots` (11), `bracket_depths` (10), `debounce_events` (10), `dependency_order` (10), `diff_runs` (11), `elevator_plan` (10), `lru_trace` (9), `merge_events` (10), `rate_limiter` (12), `rotate_outer_ring` (10), `seat_groups` (10), `sliding_max` (11), `spiral_order` (11), `stack_machine` (12), `text_cursor` (11), `top_k_stable` (10), `undo_redo` (12), `vending_change` (10), `window_dedupe` (11) |
| state | state-machine | 1 | `quote_brackets` (9) |
| state | state-walk | 1 | `grid_walk` (8) |
| state | version-check | 1 | `accept_if_current` (8) |

Removed in version 2: `isqrt_ceil_div`, `next_pow2_align` and `merge_k_sorted` (a standard-library call or a textbook short form solves each), and `parse_ipv4`.

With 83 tasks, a pass rate near 50% has a 95% interval about 11 points either side (Wilson); near 20% or 80% it is about 9 points. The suite is planned to grow to about 120 tasks. See [ROADMAP.md](ROADMAP.md).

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

Per the planning notes, an independent second reader solved all 42 tasks of version 1 from the prose alone on the first try and one unclear sentence was fixed (the `kv_line` task; see the commit "Second-reader review: kv_line prose fix"). That reading itself is not in the repo, only the fix.

## How to write a task

The full guide and the checklist are in [../v3/taskkit/README.md](../v3/taskkit/README.md). The steps, shortened:

1. **One skill per task.** Look at the subfamilies above and do something different. Change the rules of a famous problem so a memorised answer fails.
2. **Write `reference.rs` first.** 15 to 40 lines. Use checked or saturating arithmetic where a value can grow, so it never panics.
3. **Write `prompt.md`.** Short sentences. State every rule, each boundary (is the limit itself allowed?), each overflow rule, what counts as a separator, and what empty input does. Give one or two examples. No signature line.
4. **Write `driver.rs`.** `public_examples()` holds exactly the prompt's examples. `edge_cases()` holds the inputs most likely to catch a slip. `random_case()` must reach every rule: small ranges, values aimed at limits, inputs that are mostly valid with one defect.
5. **Write the wrong versions.** Each breaks one rule the way a model would: off by one, `str::parse` accepting `+3`, an unchecked subtraction at zero, a forgotten overflow rule, a missing sort. Add one nearly right version that breaks only a rare rule. Look at stored model answers under `results/` for real mistakes. Never delete a wrong version to get a pass.
6. **Admit it:** `python3 v3/taskkit/admit.py <id>`, then on a real runner with `v3-admit.yml`.
7. **Second reader**, then `python3 v3/taskkit/build_catalog.py`.

Output must be deterministic: no hash-map iteration order, no time, no addresses. The commands for each step are in [RUNBOOK.md](RUNBOOK.md#add-a-task).

## The real-work track

Besides puzzles, the plan includes tasks from real code: writing a unit test that kills a mutant of a function in a public Rust workspace (the target project). The survey, the extractor and the mechanical acceptance check are in [../v3/realwork/README.md](../v3/realwork/README.md). No such task is in the catalog yet. See [ROADMAP.md](ROADMAP.md).
