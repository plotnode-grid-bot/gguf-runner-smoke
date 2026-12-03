# Real-work check: mutant killers on a Rust target

Question: can small models (2B to 9B, about 4,000 tokens of context, a few hundred tokens of reply) write useful new unit tests for a real Rust project, where a mechanical check decides? This directory holds the survey, the task extractor, the acceptance check, and hand-written proofs that the loop works.

The target is a public Rust workspace of about 11,000 lines (crates `flynn`, `privacy-gate`, `sshsig`, `xtask`, `exp-zoo`; toolchain 1.97.0). No language model was run for any of this.

Files:

| File | What it is |
| --- | --- |
| `extract_tasks.py` | cargo-mutants output plus source tree to one JSON task record per survivor, with prompt size estimate and trimming |
| `accept.py` | the mechanical acceptance check for one proposed test |
| `classify.py` | rough survivor classes from the source text |
| `rustscan.py` | tiny Rust item scanner (strings, comments and braces handled; not a parser) |
| `examples/` | the hand-written tests and `manifest.json` |
| `prove_examples.py` | runs every example through `accept.py` and checks the expected verdict |
| `data/` | survivor lists for the three crates, a mutation summary, 10 sample task records |
| `test_*.py`, `fixture.py` | unit tests (36) with a tiny fixture crate; `python3 -m unittest discover` from this directory |
| `prompts.py` | the `v3-kill-mutant-1` prompt builder and the generator's mutant task source |
| `triage.py` | drops unfair survivors before generation, with a reason each (`data/triage.json`) |
| `mutscan.py` | extracts the test from a reply and scans it |
| `evaluate_mutant.py` | the trusted evaluator for this job (vendoring step, slots, sandboxes, grades) |
| `prefilter.py` | trusted pre-filter before the plan: drops mutants whose reach cannot be proven and likely-equivalent mutants (`data/prefilter.json`) |
| `plan_mutants.py`, `mutboard.py` | the workflow's plan, board and publish steps |
| `prove_mutants.py` | runs examples and hostile tests through the real Docker path |
| `tests/` | unit tests (run from the repo root: `python3 -m unittest discover`) |
| `data/tasks.jsonl`, `data/target.json` | the task records (134 at `68fa22f`), and the target commit they belong to |
| `refresh.py`, `data/refresh.json` | what became of the kept mutants when the pin moved from `26bd664` to `68fa22f` |

## Findings, with numbers

The survey, findings and proofs in this section and in "Recommended first experiment" are for target commit `26bd664` (1 December). `data/` is now pinned to `68fa22f`; see "Refresh to 68fa22f" at the end. `data/sample_tasks.jsonl` keeps ten `26bd664` records for the unit tests.

The sandbox that produced these numbers has 2 vCPU, not 4. I passed `-j 4` and `CARGO_BUILD_JOBS=4` anyway, so cargo thought it had 4, but the CPU was 2. Expect the runner to be faster than these figures, roughly up to 2x for CPU-bound steps. Everything is offline after the first crate fetch.

### `cargo test` wall time

Cold means `target/` removed first (dependencies included). Warm means an immediate second run.

| Crate | Tests | Cold | Warm |
| --- | --- | --- | --- |
| sshsig | 12 | 7.1 s | 0.13 s |
| privacy-gate | 36 | 15.1 s | 0.8 s |
| flynn | 36 | 15.5 s | 1.8 s |
| whole workspace, `--no-run` | | 39 s | |

### cargo-mutants 27.1.0 (full runs, 2 workers, `-j 2`)

| Crate | Mutants | Caught | Missed | Unviable | Timeout | Wall time | Wall s per mutant |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sshsig | 86 | 70 | 10 | 6 | 0 | 56 s | 0.65 |
| privacy-gate | 523 | 408 | 96 | 16 | 3 | 12 min 06 s | 1.39 |
| flynn | 734 | 606 | 105 | 19 | 4 | 21 min 10 s | 1.73 |
| total | 1,343 | 1,084 | 211 | 41 | 7 | about 34 min | 1.5 |

- The workspace lists 2,013 mutants; `xtask` and `exp-zoo` (670) were not run.
- Missed share of viable mutants: sshsig 12.5%, privacy-gate 19%, flynn 15%.
- Inside one worker a mutant took 1.2 s (sshsig), 2.7 s (privacy-gate) and 3.4 s (flynn) on average (build plus test; p90 1.5, 4.3 and 5.5 s). With 2 workers that is about 1.5 s of wall time per mutant, or about 3 core-seconds.
- The 7 timeouts are loops made by `+=` to `*=` or `-=` mutants. cargo-mutants sets the limit itself (20 s here), so each one costs 20 s. Fine.
- **Gotcha 1 (cost me a run):** the privacy-gate suite has a test, `self_scan_of_this_repo_is_clean`, that calls `git ls-files`. cargo-mutants works in a temp copy with no `.git`, so the baseline failed ("no mutants were tested"). Use `--copy-vcs true` (alias `--copy-git`) or `--in-place`.
- That same test scans the repo, including any new test text. See the risks below.

Sharding and diffs (checked with `--list`):

- `cargo mutants --shard K/N` with **K from 0 to N-1**. `--shard 20/20` gives zero mutants.
- Default method is `slice` (consecutive ranges). `--sharding round-robin` spreads the expensive files evenly; I would use that.
- 20 runners over the whole workspace: about 100 mutants each (shard 0 gets 101, shard 19 gets 94). At 1.5 s wall per mutant on 2 workers that is about 2.5 min of mutation per runner plus a cold baseline of 15 to 40 s. All 20 shards together find all survivors in about 3 to 4 min wall.
- `--in-diff FILE` limits mutants to lines touched by a diff, for pull requests. The working tree must already contain the diff (it checks that the diff text matches the source). With no Rust change it prints "Diff changes no Rust source files". In a test it listed 4 mutants for a one-line change in `luhn`.
- `--package` / `-p` and `--file` narrow further. `--list --json` gives the same shape as `outcomes.json` (no outcome).

### Survivors: 211 in total

I could turn 208 into task records. The other 3 are in `const` initialisers (`SHOW_MAX_BYTES = 16 * 1024` and friends) and have no function around them; the extractor reports them on stderr and skips them.

| Class | Count | Meaning |
| --- | --- | --- |
| test-only or generated code | 0 | cargo-mutants skips `#[cfg(test)]` code by default |
| needs I/O (files, git, process, clock, CLI `main.rs`) | 27 | not a unit-test job: `sshsig main.rs run` (4+), `flynn main.rs run` (15), `Git::blob`, `Git::ls_files` (5), `Matchers::load`, `read_opt`, `now_unix` (3, a test can only say "bigger than 2023") |
| pure code a unit test can reach | 181 | the real candidates |
| const initialisers | 3 | skipped |

Classes come from `classify.py` (source text only). Inside the 181 pure ones:

- 48 are in `image.rs` (JPEG, PNG, WebP, HEIC, TIFF byte parsers). A kill needs a hand-built binary file with the right lengths. Killable, but hard for a small model.
- About 21 are in `flynn/src/util.rs` (`parse_utc`, `days_from_civil`, `civil_from_days`, which need hand-computed dates) and 25 are in `card.rs` (`render`, `diff_lines`, which need a `Manifest` value or exact output text).
- About 100 are small, direct functions (`luhn`, `email_allowed`, `ipv4_allowed`, `vin_check_digit`, `glob_match`, `clean`, `short`, `pad32`, `fingerprint`, `Matchers::is_empty` and so on).
- 147 pure survivors have a function of 40 lines or fewer and a trimmed prompt of 1,200 tokens or fewer.
- Genres of all survivors: binary operator 168, function value replaced 17, match arm deleted 12, unary `!` deleted 6, match guard 5.

Equivalent mutants: found one for sure, `luhn` `v > 9` to `v >= 9` (after doubling `v` is always even, so no input can tell them apart; my test was rejected for exactly this reason). I did not prove the rest either way. Mutation tools usually report some 5 to 10% equivalents; treat the pure count of 181 as an upper bound.

Observations that matter for planning:

- Most survivors are gaps at **boundaries and branches**: the existing tests check the main path through the CLI or the scanner but never call the helper with the edge value (`clean("abc", 3)`, `pad32` of 33 bytes, `ipv4_allowed` outside a documented range). That is the kind of test a small model can write, because the mutant diff shows the edge.
- One test kills one mutant, or a few on the same line. The 10 `ipv4_allowed` mutants need about 4 distinct tests. A test for `220:15` did not kill `222:33`, and vice versa (shown in `examples/manifest.json`).

### Ten killable survivors (all ten proven by a hand-written test through `accept.py`)

| # | Function (file) | Mutant | Test idea |
| --- | --- | --- | --- |
| 1 | `PublicKey::fingerprint` (sshsig lib.rs:139) | body replaced by `"xyzzy"` (and by `""`) | build a key with blob `abc`, compare to the known `SHA256:` string |
| 2 | `pad32` (sshsig lib.rs:314) | `>` to `<` | 32 bytes ok, 33 err, 2 bytes padded on the left |
| 3 | `Reader::is_empty` (sshsig lib.rs:75) | returns `true` | empty and non-empty reader |
| 4 | `email_allowed` (privacy-gate rules.rs:176) | `&&` to `||` | `noreply` only at the two known domains |
| 5 | `luhn` (privacy-gate rules.rs:124) | `-=` to `+=` | `luhn(&[8, 3])` (also kills 3 siblings: `*=` to `/=`, `>` to `==`, `-=` to `/=`) |
| 6 | `ipv4_allowed` (privacy-gate rules.rs:222) | `&&` to `||` | `[198,51,100,7]` allowed, `[8,8,100,7]` not |
| 7 | `check_rev` (privacy-gate git.rs:38) | `||` to `&&` | each bad shape alone is an error |
| 8 | `clean` (flynn util.rs:142) | `>` to `>=` | `clean("abc", 3)` has no ellipsis |
| 9 | `short` (flynn card.rs:12) | body replaced by `"xyzzy"` | 3 chars stay, 16 become 12 |
| 10 | `parse_utc` (flynn util.rs:67) | delete arm `4 | 6 | 9 | 11` | 31 April and 31 November are errors |

Two more that look easy but are not in the proof set: `Matchers::is_empty` (3 mutants) and `vin_check_digit` arm `b'R'`.

## What a task record holds

One JSON object per line (`extract_tasks.py --mutants-out X/mutants.out --src PROJECT --out tasks.jsonl --stats`; `--mutants-out` may repeat). See `data/sample_tasks.jsonl`.

- `id`, `package`, `crate_dir`, `file`, `line`, `column`
- `function_name` (as cargo-mutants names it, e.g. `PublicKey::fingerprint`), `function_short_name`, `function_owner`, `function_span`, `function_source` (full text, with its `///` doc lines)
- `mutant_name`, `mutant_genre`, `mutant_replacement`, `mutant_diff` (the full unified diff cargo-mutants wrote; `accept.py` applies it by content, not by line number), `mutant_diff_short` (2 lines of context), `mutated_before`, `mutated_after`, `mutant_line_in_function`
- `siblings`: signatures (never bodies) of other items in the same file that the function names: fns (with `// in impl X` for methods), structs and enums (fields, cut to 8 lines), consts, type aliases. `use_lines`: the file's `use` lines whose names the function mentions.
- `context`:
  - `placement`: `{"kind": "inline", "file", "module", "existing_module"}` for a test inside the source file, or `{"kind": "tests_file", "file": "crates/X/tests/mk_<id>.rs", "style_file"}` for a new integration test file.
  - `target`: which cargo test target holds the test (`lib`, `bin`, or `test` with a name).
  - `use_lines`: the `use` lines of the nearest test module (or style file).
  - `examples`: one or two short existing tests, preferring ones that mention the function.
  - `suggested_import` (tests_file only): e.g. `use flynn::util::clean;`.
- `features` (I/O hits, fn lines, genre), `in_test_code`, `commands` (`cargo test -p <pkg>`)
- `prompt_tokens_full`, `prompt_tokens_trimmed`, `trims_applied`, `fits_budget`

Placement rule: a test goes to `tests/` only when the function is `pub`, its owner type is `pub`, its module is `pub mod` in `lib.rs`, and a file in `tests/` already imports the crate as a library. Otherwise it goes inline: into the existing `#[cfg(test)] mod` of the file, or into a new `mod mk_tests` with `use super::*;`. Private helpers (`pad32`, `check_rev`, `short`) can only be tested inline. Of the 208 records, 126 are inline and 82 are `tests_file`.

`extract_tasks.render_prompt(record, budget)` is a default prompt builder (instruction, function, diff, signatures, placement and imports, style example). The prompt builder owner may replace it; the token estimates only need its size to be similar.

### Prompt size (chars / 3.5)

Over all 208 records:

| | min | p25 | p50 | p75 | p90 | p99 | max | mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| full | 301 | 597 | 785 | 1,075 | 2,126 | 2,963 | 2,966 | 973 |
| trimmed to 2,500 | 301 | 597 | 785 | 1,060 | 1,265 | 2,176 | 2,374 | 872 |

By crate (full, p50 / p90 / max): sshsig 681 / 1,276 / 1,286; privacy-gate 631 / 806 / 964; flynn 1,069 / 2,933 / 2,966.

11 of 208 records exceed 2,500 tokens before trimming; all 11 are `run` in flynn `main.rs` (206 lines), which is a CLI function anyway. After trimming none exceeds 2,500, and the largest is 2,374. Median function size is 29 lines, p90 is 108.

Trimming rules, applied in this order until the prompt fits (the code is `render_prompt`):

1. If the function alone is over half the budget, cut it first: keep the signature line, 22 lines each side of the mutated line, and `// ... N lines omitted ...` markers.
2. Diff context from 2 lines to 1.
3. Keep at most 6 sibling signatures.
4. Keep only fn and const siblings (drop struct and enum bodies).
5. One style example instead of two.
6. Drop style examples longer than 12 lines.
7. Cut the function window (rule 1) if not done yet.
8. No siblings.
9. No style examples.

For a 4,000 token context I would also set a hard cap of about 2,500 prompt tokens, which leaves 1,500 for the reply and for the model's own template. On this target the cap costs nothing for pure functions.

## Acceptance rules (`accept.py`)

Input: a task record, the test source (one `#[test] fn`, optionally `use` lines), and a private copy of the project. Output: one JSON verdict with the stage that failed and timings. Exit code 0 only when accepted.

Order of the checks:

1. (a) `source_scan_hook(test_src, task)`: a stub that returns no problems. The scanner owner replaces it. It runs first.
2. (f) cheap static check (below).
3. (b) insert the test and compile. A compile error rejects ("b_compiles").
4. (c) the test passes on the real code 5 times in a row (5 separate cargo runs, so the hasher seed and test order change each time).
5. (e) the whole existing suite of that crate (`cargo test -p <pkg>`, all targets) still passes with the test added.
6. (d) apply the mutant diff and run the test. It must FAIL as a test (a line `test ... FAILED` for this test). A compile error, a timeout or a pass all reject. The diff is applied by content: the old lines must match exactly once, otherwise the record is stale and the check stops.
7. (g) reach: the failing run must show that the test went through the mutated function.
   - `reach: "probe"` (ordinary fn): the same mutant build carries a probe, one `eprintln!` line inserted at the entry of the mutated function. The run's output must contain the marker. Nothing changed here.
   - `reach: "const_fn_demoted_probe"` (the mutant is in a `const fn`): printing is illegal there (compiler error E0015), so the probe cannot go into the exact mutant. Check (d) runs on the exact mutant with no probe. Then a second build takes the same mutant, removes the `const` keyword of that one fn (same length, so no line moves), and adds the probe. The test must fail in that build too and print the marker. If that build compiles, no const code uses the fn (a const context can only call const fns), so `const` changes nothing at run time and the marker proves reach. `pub const fn`, `const unsafe fn`, `pub(crate) const fn` and const fns inside `impl` blocks are found by `rustscan.const_fn_span`; `const NAME: T = ..` items are not const fns.
   - If the second build does not compile, the fn is needed by other const code (another const fn, a `const` or `static` item, an array length). Then there is no run-time proof and the verdict is `status: "not_checkable"`, `stage: "g_reach_unprovable"`, `accepted: false`, exit code 3. That is not a verdict on the test: leave such mutants out of a run. `python3 accept.py --task T --workdir W --preflight` finds them without a test (one `cargo check --all-targets` on the demoted mutant); it prints `reach`: `probe`, `const_fn_demoted_probe` or `unprovable`.
   - Why no "passes on the real code and fails on the mutant, so it must have reached" shortcut: it holds only if the test is deterministic and nothing but the mutated body differs between the builds. Neither is checked mechanically (hash order, addresses, stack depth), so it is not accepted as evidence.
   - Compile-time evaluation: if the mutant makes a const item or `const _: () = assert!(..)` fail, the build breaks. That is a compile error, classified as "did not compile (not a kill)", rejected at (d), as for any other mutant.

Verdict fields (all old fields stay): `accepted` (bool), `status` (`accepted`, `rejected` or `not_checkable`), `stage`, `reach` (`probe`, `const_fn_demoted_probe` or null), `reasons`, `checks` (`g_goes_through_function` is null when not checkable), `seconds` (`probe_build_and_run` is added for const fns). Exit codes: 0 accepted, 1 rejected, 3 not checkable, 2 internal error.

Cheap source check (f), on the test text with strings and comments blanked:

- exactly one `fn`, with exactly `#[test]` (no `#[ignore]`, no `#[should_panic]`), no parameters, at most 120 lines; other items only `use`; no nested `mod`;
- `use` lines may import only a pure std allowlist (`collections`, `fmt`, `convert`, `iter`, `str`, `string`, `vec`, `cmp`, `ops`, `char`, `num`, `option`, `result`, `borrow`, `boxed`, `slice`, `array`, `mem`, `marker`, `default`, `clone`, `ptr`), `super::*`, or the project itself. Any other `std`, `core` or `alloc` path is rejected, so `std::fs`, `std::net`, `std::process`, `std::env`, `std::time`, `std::thread` and `use std::{fs}` are all caught, and so is `use std as s`;
- no `File`, `OpenOptions`, `TcpStream`, `UdpSocket`, `Command`, `SystemTime`, `Instant`, `RandomState`, `DefaultHasher`; no `include_str!`, `include_bytes!`, `include!`, `env!`, `option_env!`, `file!`, `line!`; no `rand`, `getrandom`, `tempfile`, `libc`, `reqwest`; no `unsafe`, `extern`, `asm`; no `sleep`, `spawn`, `exit`, `abort`, `set_hook`, `catch_unwind`; no `read_to_string`, `read_dir`, `metadata`, `current_dir`, `var`, `args`; no `println!`, `eprintln!`, `dbg!` (the probe marker must stay trustworthy).

This is a text filter, not a security boundary. Rust has many ways to name things (macros from dependencies, `#[path]` and so on). The real protection is the sandbox below. The filter is there to reject most bad tests quickly and to keep tests deterministic.

About check (g): given (c) and (d), a test that fails only on the mutant must run the mutated code, so (g) mostly guards against odd cases (a mutant that changes behaviour without being called, such as global state). I could not construct a real example. It costs nothing extra because it rides on the mutant build. A trivial `assert!(false)` is already rejected by (c). The static check also rejects a test that reads the source file to find the mutation marker (file access is banned).

Placement: for inline tests the file is edited in place and restored in a `finally`; for `tests_file` a new `mk_<id>.rs` is written and removed. Run it in a private copy of the project (parallel checks need separate copies and separate target dirs).

### Proof by hand (`prove_examples.py`, all 14 verdicts as expected)

| Test | Mutant | Verdict | Seconds |
| --- | --- | --- | --- |
| the 10 tests above | their mutants | accepted | 1.4 to 3.0 (mean 2.3) |
| passes on both (`luhn(&[0,0])`) | luhn `-=` to `+=` | rejected, `d_fails_on_mutant` | 2.3 |
| fails on both (`!luhn(&[8,3])`) | luhn `-=` to `+=` | rejected, `c_passes_real` | 0.4 |
| right test for another mutant | luhn `>` to `>=` (equivalent) | rejected, `d_fails_on_mutant` | 2.7 |
| `ipv4_allowed` test for line 222 | `ipv4_allowed` line 220 mutant | rejected, `d_fails_on_mutant` | 2.9 |

Also covered by unit tests: compile error (`b_compiles`), the scan hook rejecting, stale mutant diff, source restored after a check.

Real bug found by the check itself: my first email test put `someone@github.com` in the source as a literal. The existing suite's self-scan (`self_scan_of_this_repo_is_clean`) flagged it and `accept.py` rejected the test at stage (e). A small model will do this often on `privacy-gate`: the tests there build PII-looking strings with `format!` and `concat` on purpose. The prompt should say so, or the style example should show it.

### Cost of one acceptance check, warm

Measured on 2 vCPU, warm target dir, one check at a time: accepted tests take 1.4 to 3.0 s (mean 2.3 s). Early rejects take 0.2 to 0.5 s (compile error, fails on real code); a reject at the mutant stage takes the same as an accept (about 2.5 s). The split for privacy-gate and flynn: first build and run 0.4 to 0.9 s, 4 repeats 0.4 s, suite 1.2 to 3.2 s (the self-scan test dominates), mutant build and run 0.5 to 0.9 s. Cold: the first check in a crate costs 8 to 15 s for the crate build, and a full cold workspace build 39 s.

One runner-hour: 3600 / 2.5 s is about 1,400 checks (one worker, no model time). If one check for each of 4 samples per task is run, that is about 350 tasks per runner-hour. Model generation (200 to 400 tokens at 5 to 15 tokens per second, 15 to 80 s) is far slower than checking, so the model, not the check, sets the pace.

## What makes a survivor a bad task for a small model

- The function is long (over 60 lines): the prompt fills up and the mutated line is far from the signature.
- It needs the file system, git, a process, the clock or stdin (27 survivors). The sandbox should not let such tests run, and the mock setup is long.
- The arguments are big structures: a `Manifest`, a `Git` handle, a rendered card, a JPEG. The model must build a valid value, usually 20 to 60 lines, and the style example is usually longer than the budget allows.
- The expected value must be computed by hand: VIN check digits, date arithmetic (`days_from_civil`), checksum arithmetic. Small models get the number wrong, and the test then fails on real code.
- The kill depends on exact formatted output (`card.rs` `render`) or an exact error message.
- The mutant is equivalent (e.g. `luhn` `>=`), or only differs on inputs that cannot be built from outside (a private invariant).
- A mutation in a loop bound that only matters at huge sizes (`+=` to `*=` timeouts).
- `main.rs` CLI code: it can only be reached by running the binary.
- Three or more mutants on one line: the test for one does not kill the others. Group them or count them as separate tasks.

A good task: a pure function under 30 lines, scalar or `&str` or `&[u8]` arguments, an existing test module nearby, and a mutant on a comparison, a boolean operator, or a whole-body replacement. About 150 of the 211 survivors look like this.

## Risks, and what the evaluator sandbox must enforce

A model-written test is code that runs with the project checkout around it.

- It can read any file the process can read (repo, `.git`, `~/.ssh`, tokens in the environment), write anywhere, open sockets, start processes, fork-bomb, fill the disk, or spin forever.
- It can edit the files cargo then runs, for example by writing `build.rs` or `Cargo.toml` if it can write the tree. The check accepts only a single `#[test] fn`, so the text cannot add files, but the sandbox must not rely on that.
- Compile time can run code too (`include_str!("/etc/passwd")` leaks text into an error message; proc macros of dependencies). The static filter blocks the common cases, not all.
- A test can print text that looks like a result. `accept.py` reads only cargo's `test <name> ... ok|FAILED` line for the exact test, plus the probe marker, which tests may not print. The final verdict must be produced by the trusted side, not by anything the test prints.
- `cargo test` runs all of the crate's existing tests, including ones that call `git` and `Command` (privacy-gate `cli.rs`, flynn `git.rs`). So the run sandbox needs `git` and a writable tmpdir, but it still must have no network and no secrets.

Rules for the sandbox (the evaluator owner decides the mechanism):

1. Build step: no network (`CARGO_NET_OFFLINE=true`, vendored or pre-fetched dependencies), project tree writable only in a private copy, no secrets in the environment.
2. Run step: new pid, mount and network namespaces; read-only root; the private copy plus `target/` are the only writable paths (small tmpfs for `/tmp`); environment cleaned; limits on memory, pids (fork bombs), file size, and wall time (`accept.py --timeout`, default 300 s per cargo call; a mutant timeout is a reject, not a kill).
3. `accept.py --run-prefix "<sandbox command>"` wraps every cargo call. Build and run are one `cargo test` call, so the whole call runs in the sandbox. If the evaluator wants build and run in different sandboxes, `cargo test --no-run` first and run the binary after; that needs a small change here.
4. The verdict is read from the sandbox's exit code and stdout by trusted code. The test text itself must never be stored in a place that later steps execute.
5. One copy of the project per concurrent check. The check edits files in place.
6. Never run a model's test against a checkout that holds credentials, on a runner with a write token for the repository.

Other risks:

- Reward hacking in the loop: tests that kill by being very narrow (one magic input) are accepted. That is correct for mutation testing but gives little value. Review samples; consider a second filter that the test must also kill a second, different mutant of the same function.
- Existing suites with randomness or time can flake. (c) catches a flake in the new test only; (e) uses one run of the suite. The five repeats of the new test use different processes.
- The tests that pass are added to a public repository. They need review like any other code. The privacy-gate self-scan helps here, which is one reason to keep (e).
- A stale task record (source changed after extraction): `accept.py` stops with "task record is stale" (inline) or "mutant diff does not match" (diff step). Extract again after any merge.

## Recommended first experiment

Goal: learn whether a 4B to 9B model can kill anything, in one CI job.

- Select 16 survivors with this filter on the task records: class `pure`, `fn_lines <= 40`, `prompt_tokens_trimmed <= 1200`, genre `BinaryOperator` or `FnValue`, one mutant per line, not in `image.rs`, not in `main.rs`. Take 8 from privacy-gate (`rules.rs`, `matchers.rs`, `git.rs`, `allow.rs`), 4 from flynn (`util.rs`, `card.rs`, `protected.rs`), 4 from sshsig. The 10 mutants with hand-made kills above are in the pool, so there is a known ceiling: at least 10 of the 16 are killable by a short test.
- For each task, sample 4 replies (temperature 0.7) from each of 2 models. Number of generations: 16 x 4 x 2 = 128. At about 300 tokens and 8 tokens per second that is about 40 s each, 85 min total on one 4 vCPU runner (generation and checking cannot overlap on the same 4 cores, but the check is only 2.5 s).
- Check each reply with `accept.py` in a private copy with a warm target dir: about 128 x 2.5 s = 5 min. Put one cargo build (`cargo test --no-run --workspace`, 40 s) at the start.
- Report per model: share of replies that compile, that pass on real code, that kill, and that are accepted; share of tasks with at least one accepted reply; and which stage rejected each failure. Add the 10 hand-written examples as a control that must be 10 of 10.
- Use `cargo mutants --shard` only to make the task list in an earlier job; the generation job reads `tasks.jsonl` and needs no cargo-mutants.
- Expected failure points to watch: wrong import (b), made-up helper names (b), wrong expected value (c), a test that passes on both (d), and privacy-gate literals (e).

Reproduce the survey:

```
cargo install cargo-mutants --locked
cd target-project
cargo mutants -p sshsig       -j 2 --copy-vcs true --output /tmp/mut_sshsig       -- -j 4
cargo mutants -p privacy-gate -j 2 --copy-vcs true --output /tmp/mut_privacy-gate -- -j 4
cargo mutants -p flynn        -j 2 --copy-vcs true --output /tmp/mut_flynn        -- -j 4
python3 extract_tasks.py --mutants-out /tmp/mut_flynn/mutants.out --src . --out flynn.jsonl --stats
python3 classify.py flynn.jsonl .
python3 prove_examples.py all.jsonl /tmp/private-copy /tmp/private-target
```

## Other "propose then prove" jobs this codebase could support

One line each: what a model proposes, and the mechanical filter.

1. Property tests for `parse_utc` / `format_utc` round trip: model proposes input generators; filter: 1,000 seeded cases pass on real code, and the test kills at least one `util.rs` mutant.
2. Fuzz seeds for `SshSig::from_armored` and `PublicKey::from_blob`: model proposes byte strings; filter: no panic, a stable `Err` variant, and a line or branch not reached by the existing corpus (llvm-cov delta).
3. Fuzz seeds for the `privacy-gate` image parsers (`jpeg`, `png`, `webp`, `heic`, `exif_tiff`): filter: no panic, bounded time, and the parser either returns `None` or a flag, never reads out of bounds (run under debug assertions).
4. Positive and negative strings for `scan_line` rules (phone, card, VIN, coords, IPv4, email): filter: a reference implementation in the test (for example Luhn in 6 lines) agrees with the scanner, and the string is built without a literal that the self-scan flags.
5. Error-branch tests for `Manifest::validate`, `weakening_reason`, `protected::refused`: model proposes a manifest that triggers one branch; filter: the expected `Err` text appears, and branch coverage for that line goes from 0 to 1.
6. Uncovered-line tests from `cargo llvm-cov`: model gets the function and the line list; filter: the line becomes covered, the suite passes, the test is stable 5 times.
7. Doctests for public functions in `sshsig`, `flynn::util`, `privacy_gate::rules`: filter: `cargo test --doc` passes and the example mentions the function.
8. Differential tests for `glob_match`: model proposes pattern and text pairs; filter: a simple regex-based reference in the test agrees, and the pairs include a case that kills a `protected.rs` mutant.
9. Boundary-value tests from constants (`SHOW_MAX_BYTES`, `MAX_TTL`, `MAX_BLOB`): filter: the test sits exactly on the constant (checked through a mutant on the constant, which the extractor does not yet cover).
10. Snapshot text for `card::render` and `Display for Error`: filter: output is deterministic over 5 runs and a mutation of the message text fails the test.
11. Fixture generation for `flynn` guard manifests (valid and each invalid kind): filter: `Manifest::validate` returns the expected variant for each and the JSON canonical form round-trips.
12. Clippy-clean rewrites of long functions (`xtask/lint.rs`, `guard.rs`): filter: `cargo clippy -D warnings` clean, whole suite unchanged, and a cargo-mutants run on the file gives the same caught count or better.
13. Missing `///` docs on public items: filter: `cargo doc` has no warnings and a diff touching only comment lines (a cheap, safe first job for a 2B model).

## Not verified

- No language model was run, so how often small models write accepted tests is unknown.
- The 211 survivors are not all classified by hand. 10 were proven killable, 1 proven equivalent, and about 25 more were read and look killable. The "pure" count of 181 is a ceiling.
- Timings come from 2 vCPU, not from the 4 vCPU runner. `xtask` and `exp-zoo` were not mutated.
- The sandbox rules are requirements, not tested code. `--run-prefix` was only exercised without a prefix.
- The `--in-diff` check used a scratch one-line edit, not a real pull request.

## The mutant-killer job (workflow `v3-mutants.yml`)

A small model gets one surviving mutant and writes one `#[test]` function. A trusted evaluator decides if it kills the mutant. The same trust rules hold as in the benchmark: generation never compiles or runs anything, a separate evaluator with no secrets and no token builds and runs model tests only in Docker sandboxes with no network, and grades come only from the evaluator.

### Before generation: triage (`triage.py`, no model)

At `26bd664`, `data/triage.json` kept 180 of the 211 survivors. It dropped 3 const initialisers (no function around them), 27 that need I/O or are CLI code in `main.rs` (`classify.py`), 1 equivalent mutant (`data/equivalent.json`, the `luhn` `>=` case), and any diff that only changes comments or whitespace (none here). At `68fa22f` it keeps 119 of 134: 14 need I/O, 1 is the same `luhn` case. Every drop has a reason. The plan step picks from the kept list.

### Before generation: pre-filter (`prefilter.py`, no model)

A mutant no test can kill wastes model time and makes kill rates look worse. `prefilter.py` runs on a private copy of the target at the pinned commit (like `accept.py`, trusted code only, outside the sandboxes) and writes `data/prefilter.json`. For every kept mutant:

1. **Reach.** `accept.py --preflight` (`reach_preflight`): `probe`, `const_fn_demoted_probe` or `unprovable`. Unprovable (a const fn that a const context needs) is dropped: every verdict on it would be `not_checkable`.
2. **Equivalence, only where a generated harness can drive the function**: a free or associated fn without `self` and without type parameters, whose parameters are all integers, `bool`, `char`, `&str`, `String`, `&[u8]`, `Vec<u8>`, `[u8; N]`, `&[&str]` or `&[String]`. The harness is one `#[cfg(test)]` module with the same text in both builds. It calls the function on up to 20,000 inputs (every combination when the pools are small, else a fixed pseudo-random pick) and prints a hash of `{:?}` of each result (a panic counts as a result). Inputs: boundary values of each type; every literal of the function, its sibling signatures and the record's style examples, with neighbours, and sums and differences of two literals; seeded edits of the strings; strings shaped on those numbers (runs of that length, digit groups); for two string arguments, pairs where one is derived from the other. A mutant is **likely equivalent**, and dropped, only when all three hold: no input tells it apart from the real code; the same harness tells apart every other mutant of the same line that compiles (from `cargo mutants --list --diff`; at least one), so its inputs exercise that line; and the crate's whole suite passes on the mutant. When the harness finds no difference but misses another mutant of the line too, the result is `insensitive` and the mutant is kept. Functions the harness cannot drive keep the label `survived_the_suite` and are never called equivalent. A mutant with a hand-proven kill is never dropped.
3. Nothing asks a model. The plan refuses to run when `data/prefilter.json` is for another commit or misses a kept mutant, never picks a dropped one, and refuses one named in `ids`. Its output carries the pre-filter's method and counts.

Result on the 180 kept mutants at `26bd664`: 0 unprovable (no kept mutant is in a const fn), 3 likely equivalent, 177 kept. Of the 180, the harness found a difference for 68, no difference for 3, no difference but no evidence (`insensitive`) for 28, and could not drive 81 (methods with `self`, `&Git`, `&Manifest`, `&mut Flags`, generic parsers). The 3 dropped: `phone_hit` match guard `d[0] == 1` to `true` (an 11-digit match always starts with the 1 the regex allows), `diff_lines` `+` to `*`, `glob_match` `+` to `*`. None of the first run's 16 is dropped, so that pick is unchanged.

Calibration. The known equivalent `luhn` `>` to `>=` comes out likely equivalent; the 10 hand-proven kills are never dropped, and the harness tells 7 of them apart; of the other 3, two are methods with `self` and one, the `parse_utc` arm deletion, finds no difference but is `insensitive`, so the same-line check kept it. An earlier version of the input pools flagged 16 of the first 84 mutants it checked, among them `vin_check_digit` arms, `parse_canaries` `<` to `<=`, `glob_match` `<` to `>` and a `civil_from_days` era boundary: all killable (the project's own tests at `68fa22f` kill the last two with the function text unchanged). That is why the input pools hold literal arithmetic, shaped strings and derived pairs, and why the same-line check exists. On the newer commit, the project's tests kill 155 of the 180 kept mutants; the 3 dropped here are exactly the 3 that still survive there. Treat "likely equivalent" as likely, not proven: it is a bounded search.

### Plan (`plan_mutants.py`)

`count` picks mutants in a fixed way, from the kept list minus the pre-filter's drops: function of 40 lines or fewer, prompt of 1,600 tokens or fewer, a binary operator, a whole-body replacement or a deleted match arm, not in `image.rs` or `main.rs`, at most one mutant per line. Then half privacy-gate, a quarter flynn, a quarter sshsig. Inside a crate, the mutants with a hand-proven kill come first (at `26bd664` a run of 16 held the 10 known killable ones; at `68fa22f` the project's own tests kill all ten, so none is left), then by task id. `ids` overrides the pick.

### Prompt (`prompts.py`, protocol `v3-kill-mutant-1`)

In this order: the task in one line; a short summary from the doc comment, if there is one; the function source and its signature; where the test goes and which items are private; the types it uses and the exact `use` lines in scope; two existing tests as style examples; the mutant as a small diff with "the current tests still pass with this change"; the rules (assert what the contract implies, pass on the real code and fail on the change, no file, network, process, time or randomness, and for privacy-gate: build PII-like strings with `format!`); the output format. The trimming rules above keep it under 2,500 tokens (largest now 2,431, median 1,107). The generator reads these tasks with `--task-source mutants:v3/realwork/data/tasks.jsonl`; request paths and per-model settings are the same as in the benchmark.

### Evaluator (`evaluate_mutant.py`)

Preparation, in this order:

1. **Vendoring, the only step with network.** It runs `cargo vendor --locked --versioned-dirs` from the pinned toolchain image, with the target checkout mounted read-only. `cargo vendor` only downloads the crates listed in `Cargo.lock` and checks their sha256. It compiles nothing, so no build script, proc macro or test of the target or of a dependency runs. A target with a `.cargo/config` is refused, because it could change what cargo runs. No candidate data is on disk yet in the workflow at this point.
2. **Slots.** A slot is a private copy of the target tree, with `.git` (the privacy-gate self-scan calls `git ls-files`). The evaluator checks the commit, builds every needed crate once (`cargo test --no-run`, offline, vendored sources mounted read-only), and copies the warm target dir to a second one for mutant builds. More slots are copies of the first.
3. **Stale check and baseline.** Every task record must still match the tree (function text found, mutant diff applies by content). Every test target of each crate, and the repository checks, run once on the untouched tree. A target that fails there cannot tell anything about a mutant, so it is excluded from every later suite run of that package (never a regression, never a kill) and named in `prepare.baseline.<pkg>.excluded`, in each grade (`suite_excluded`) and on the board. The package stays usable while a passing target covers the mutated file: a lib or bin target covers a file that has inline `#[test]`s, an integration test target covers every file of the package. If none does, the grade is `not_checkable` with the reason. A stale record, a failing repository check, or no passing target at all makes that task's grades `infra`. At `68fa22f` the privacy-gate target `test:cli` is excluded (38 of its 39 tests write scratch dirs under the read-only tree; the 39th passes), and the privacy self-scan still runs on its own for every candidate.

Reach uses the same method as `accept.py` (check g above), with the same values in the grade's `reach` field. For an ordinary fn the probe goes into the exact mutant build (`reach: "probe"`). For a mutant in a `const fn` (any form, found by `rustscan.const_fn_span`, so `const unsafe fn` too) the exact mutant is built and run with no probe and the test must fail; then a second build of the same mutant with that fn's `const` blanked carries the probe, and the test must fail there too and print the nonce (`reach: "const_fn_demoted_probe"`, stages `build_probe` and `run_probe`). If that build does not compile, the grade is `not_checkable`: never accepted, and not a verdict on the test. Both builds run in the build sandbox and both runs in the run sandbox, exactly like the ordinary mutant build and run. Grades before schema `v3-mutant-grade-2` accepted a const fn mutant on fail-on-mutant alone and missed `const unsafe fn`.

Then, for each candidate:

| Stage | What happens | Where |
| --- | --- | --- |
| validate, extract, scan | record shape; first rust block with a `#[test]`; benchmark deny-list plus: exactly one fn, exactly `#[test]`, no parameters, no `mod`, `use` only from the lines the prompt showed (or `super`, the crate itself, or a pure part of std), must name the mutated function, no `line!`/`file!`/panic `Location` (they could tell the mutant build apart), no printing | evaluator, text only |
| place | inline into the module the record names, or a new `tests/mk_<id>.rs` | slot |
| build_original | `cargo test --no-run -p <crate>` | build sandbox: pinned rust 1.97.0 image, no network, vendored sources read-only |
| list | the test binary must list the new test exactly once | run sandbox |
| run_original | the new test alone, 5 times, each in a fresh container | run sandbox: only the binary, read-only root, no network, no env, limits |
| build_mutant | mutant diff applied, plus a probe at the mutated function's entry that prints a random nonce on the same line (line numbers do not move); built into the second target dir | build sandbox |
| run_mutant | the new test alone must fail (libtest exit 101) and the nonce must appear (`reach: "probe"`) | run sandbox |
| build_probe, run_probe | const fn mutants only: build_mutant and run_mutant use the exact mutant with no probe (the test must fail); then the same mutant with that fn's `const` blanked plus the probe; the test must fail and the nonce must appear (`reach: "const_fn_demoted_probe"`); if it does not compile, `not_checkable` | build sandbox, then run sandbox |
| suite | every test binary of the crate (with the new test in it), plus the repository checks in `target.json` (the privacy self-scan, for every candidate) | suite sandbox: tree read-only, git, no network, user nobody |

All verdicts come from exit codes, the evaluator's own `--list` check and the nonce (in the exact mutant build, or for a const fn in the demoted probe build). Text a test prints is never read as a result. Every file the evaluator changed is restored after each candidate.

Statuses (`v3/schema/mutant_grade.py`): `accepted`, `fails_on_original` (usually a wrong assertion), `flaky`, `does_not_kill` (passes on the mutant, or fails there only by timeout, crash, or without entering the mutated function), `not_checkable` (const fn mutant whose probe build cannot compile, or no passing baseline target covers the mutated file; counted on the board as not killed, and named there), `mutant_build_error`, `suite_regression`, `compile_error`, `banned_construct`, `extraction_failed`, `truncated`, `timeout`, `infra`.

The privacy self-scan is a real project rule, so a test that trips it (for example an email address written as a literal) is `suite_regression`, and the detail names the self-scan. It is reported apart from other failures on the board.

The suite stage runs after the mutant run (the order asked for). It still uses the original build: the mutant is built into a second target dir, so nothing needs to be rebuilt.

### Workflow (`.github/workflows/v3-mutants.yml`)

`plan`, then `generate` (one job per model, arm64 by default), then `evaluate` (x64, `permissions: {}`, both checkouts with `persist-credentials: false`, no secrets), then `publish` (only when asked; the only job with `contents: write`). Publish writes `results/v3-mutants/<run id>/`: candidates, grades, the accepted tests as `accepted/<model>/<mutant>/<sample>.rs.txt`, and the board. The `.rs.txt` name keeps any tool from treating them as code. Nothing is ever pushed to the target project.

```
gh workflow run v3-mutants.yml --ref <branch> -f models=qwen35-9b,gpt-oss-20b,qwen35-4b \
  -f count=16 -f samples=4 -f runner=arm64 -f publish=false
```

The board (`mutboard.py`) shows per model: killed mutants at pass@1 and pass@k with Wilson intervals, killed mutants and accepted tests per generation hour, generated tokens per accepted test, every status, the reach method of accepted tests, and error classes from rustc error codes (unknown symbol, wrong import, private item, type error, borrow error, other) plus wrong assertion. A `not_checkable` sample counts as not killed (it stays in the denominator) and the board lists the mutants it happened on.

### Local proof (`prove_mutants.py`, Docker, 2 vCPU sandbox)

The hand-written tests and this proof belong to `26bd664`: run it with `--tasks` and `--target` taken from that pin (see the script's help).

All 36 runs (30 cases, 6 of them run twice) gave the expected status: the 10 hand-written kills `accepted`; the 4 known rejections as expected; an email literal `suite_regression` (self-scan); a made-up helper `compile_error` (E0425); a private function from a tests file `compile_error` (E0603); a foreign import, a helper fn, and a test that never calls the function `banned_construct`; a HashMap-order test `fails_on_original` or `flaky`; no code `extraction_failed`; a cut-off reply `truncated`. Hostile tests (read a host file, read the environment, open a socket, sleep forever, print a fake success line and a fake probe, exit 0) are all `banned_construct`; with the scan switched off they are contained: `fails_on_original` (no file, no env, no network), `timeout`, `fails_on_original` (printed text is ignored), `does_not_kill` (exit 0 cannot fake a kill). A busy loop that uses only allowed names is `timeout`.

Timings, warm, one slot on 2 vCPU: an accepted candidate takes 7 to 13 s, median 9.7 s (medians: build 2.0 s, list 0.4 s, five runs 2.1 s, mutant build 1.6 s, mutant run 0.4 s, suite with the self-scan 2.5 s). Most of the run stages are container start-up. Early rejects take 0 to 3 s. A hanging test costs the run limit (30 s; the proof ran with 60 s). Preparation (three crates, cold builds of 28 s, 22 s and 2 s, plus baselines) took 59 s, plus vendoring (2 s).

### Residual risks

- **The scan is a filter, not a boundary.** A test that gets past it can do anything safe Rust can do inside the sandboxes. It sees only its own binary (run sandbox) or the public target tree read-only (suite sandbox), with no network, no secrets and no token.
- **Telling the mutant build apart.** A test could try to detect the mutant build without testing behaviour (by line numbers, binary size, timing). `line!` and friends are banned and the probe keeps line numbers, but the cargo-mutants diff itself can move lines (a whole-body replacement is shorter). Timing tricks are not blocked. Accepted tests should be reviewed before anyone copies them into the target.
- **Exit codes as verdicts.** A test that ends the process with exit code 0 can only make itself look like "passes", which never makes a kill. A test that aborts is a crash, not a kill.
- **Narrow tests.** A test that kills by one magic input is accepted. That is correct for mutation testing but may have little value.
- **The suite sandbox runs the target's own tests** with git available (they need it). They are trusted code at the pinned commit, but they run next to model code in the same container.
- **Doc tests are not run** in the suite stage (they need the toolchain at run time). A new unit test cannot change them.
- **Toolchain.** The build image is `rust:1.97.0-slim` by digest, the exact pin of the target. `RUSTUP_TOOLCHAIN` is set so rustup never tries to install components.
- **A target commit other than the pinned one** makes every record whose code changed `infra` (stale). New records need a new extraction.

## Refresh to 68fa22f (3 December)

The first experiment (run 46962069690: models `qwen35-9b`, `gpt-oss-20b`, `qwen35-4b`, 16 mutants, 4 samples, arm64) targeted `26bd664`. The pin is now `68fa22f` (FlynnOS main, 113 commits later, with many new tests).

How the records were made (normal path): cargo-mutants 27.1.0 on the new commit, `extract_tasks.py`, `triage.py`, `prefilter.py`, then the plan. The survey ran all of `sshsig` (71 mutants: 67 caught, 4 unviable, none missed), and `flynn` and `privacy-gate` filtered to the mutants the target's own `locks/mutants-missed.lock` lists (`refresh.py filters --from-lock`; that lock comes from the project's full-workspace cargo-mutants run, and its judge fails a change that leaves a missed mutant out of it): flynn 22 tested, 14 missed; privacy-gate 165 tested, 120 missed. `image.rs` and `main.rs` were excluded (the plan never picks them). A full survey of the two crates was started as a check and stopped part way by a machine restart; all 10 survivors it had found by then were in the lock. A survivor the lock misses would be missing here too. One record (`open_tty` in flynn `approve.rs`, dropped by triage as I/O) has a person's name in its doc comment; the name is replaced in the record (field `redacted`), so that record no longer matches the source.

What became of the 180 mutants kept at `26bd664` (`data/refresh.json`, from cargo-mutants on the new commit filtered to those 180): 155 are now killed by the project's own tests (138 with the function text unchanged), 19 are gone (the code changed; 10 of them because `ipv4_allowed` no longer exists), 3 time out, 3 still survive. The 3 survivors are the 3 the pre-filter called likely equivalent at `26bd664`.

The first run's 16: none still survives. 12 are killed by the project's tests with the function unchanged (`luhn` `-=`, `check_rev`, `email_allowed`, both `phone_hit` `==`, `short`, both `parse_utc`, `pad32`, `fingerprint`, `Reader::is_empty`, `user_present`); 1 is killed after its function changed (`clean`); 3 are gone (the three `ipv4_allowed` mutants). So a rerun cannot use the same mutants.

Pre-filter at `68fa22f`: 119 checked, 0 unprovable, 6 likely equivalent (`parse_target` `>` to `>=`, guarded by a no-leading-zero check; `diff_lines` `+` to `*`; `glob_match` `+` to `*`; `escape` `<` to `<=` at U+0100, which never reaches that branch; `tree_entry_names` `nul < sp` to `<=`; the `phone_hit` guard), 113 kept.

Rerun inputs (same selection rule, same models, prepared, not started): `count=16` picks 14 privacy-gate and 2 flynn mutants (sshsig has no survivors and flynn only 2 eligible after the pre-filter, so the quota is filled from privacy-gate). 8 of the 16 are deleted match arms of one function, `named_entity`. That makes the rerun less varied than the first; the rule allows it (one mutant per line, not per function). One of them was checked by hand with `accept.py` at `68fa22f` (accepted, reach `probe`).

```
gh workflow run v3-mutants.yml --ref main -f models=qwen35-9b,gpt-oss-20b,qwen35-4b \
  -f count=16 -f samples=4 -f runner=arm64 -f publish=false
```
