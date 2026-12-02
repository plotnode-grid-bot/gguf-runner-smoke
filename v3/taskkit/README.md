# v3 task kit

A v3 task asks a small model to write one Rust function from a prose
description. The test is not a fixed list of assertions. The candidate must
agree with a reference solution on hand-picked edge cases plus thousands of
seeded random inputs.

## The pieces

- `common.rs`: the random generator (splitmix64), argument parsing and the
  code that builds the list of inputs for a run. Both programs include it,
  so they always see the same inputs.
- `runner_main.rs`: the runner. It links the candidate and the task's
  driver, calls the candidate on every input, and writes one line per case
  to an outputs file: `<index>`, a tab, then the `Debug` text of the result
  (backslash, tab, CR and LF escaped), `PANIC`, or `TIMEOUT`.
- `judge_main.rs`: the judge. It links the reference and the driver,
  rebuilds the same inputs, compares them with the outputs file, and prints
  one `CHECKER_RESULT {json}` line.
- `materialize.py`: writes the two cargo workspaces.
  `materialize_judge(task_dir, out_dir)` holds the reference and the judge.
  `materialize_candidate(task_dir, source, out_dir)` holds the candidate and
  the runner, and no reference. `stub_source(task)` builds a do-nothing
  candidate from the signature.
- `admit.py`: the admission test. A task goes into the suite only when it
  passes.
- `build_catalog.py`: writes `v3/tasks/catalog.json` with a hash per task
  and one suite hash. Run it after any change to a task; `--check` tells CI
  whether the file is current.

The candidate crate is built with `unsafe_code` forbidden. That also bans
`#[no_mangle]`, `#[export_name]` and `#[link_section]`.

## Running it

    python3 v3/taskkit/admit.py                    # all tasks
    python3 v3/taskkit/admit.py grid_walk --report /tmp/admit.json
    python3 v3/taskkit/admit.py --jobs 2           # tasks in parallel
    python3 v3/taskkit/build_catalog.py
    python3 -m unittest discover -s v3/taskkit

By hand, for one candidate:

    python3 v3/taskkit/materialize.py judge v3/tasks/grid_walk /tmp/j
    python3 v3/taskkit/materialize.py candidate v3/tasks/grid_walk my.rs /tmp/c
    (cd /tmp/j && cargo build --offline --release -p judge)
    (cd /tmp/c && cargo build --offline --release -p runner)
    /tmp/c/target/release/runner --mode hidden --seed 1 --cases 2000 --out /tmp/o.tsv
    /tmp/j/target/release/judge --mode hidden --seed 1 --cases 2000 --outputs /tmp/o.tsv

Both programs also take `--only INDEX` to run a single case. The judge
takes `--list-inputs` to print every input of a run.

## Files of a task

    v3/tasks/<id>/task.json     id, entry, signature, family, subfamily, version, cases, case_timeout_ms
    v3/tasks/<id>/prompt.md     what the model reads (the signature is added for it)
    v3/tasks/<id>/reference.rs  a correct solution
    v3/tasks/<id>/driver.rs     inputs and glue
    v3/tasks/<id>/wrong/*.rs    plausible wrong solutions, at least 6

`driver.rs` defines:

    pub type Input = ( ... owned argument values ... );
    pub fn public_examples() -> Vec<Input>;          // exactly the examples in prompt.md
    pub fn edge_cases() -> Vec<Input>;               // hand-picked, never shown to a model
    pub fn random_case(rng: &mut Rng) -> Input;      // seeded, biased toward the rules
    pub fn show(input: &Input) -> String;            // one line, like a call
    #[cfg(feature = "runner")]
    pub fn call_candidate(input: &Input) -> String;  // format!("{:?}", candidate::f(..))
    #[cfg(feature = "judge")]
    pub fn call_reference(input: &Input) -> String;  // format!("{:?}", reference::f(..))

`Rng` offers `next_u64()`, `below(n)`, `between(lo, hi)` (inclusive),
`between_i64(lo, hi)`, `pick(&slice)` and `chance(num, den)`. Each random
case gets its own generator from the seed and its number, so a seed means
the same inputs forever. Changing `random_case` changes the inputs, which
is why the catalog hashes every task file.

## How to write a task

1. Pick one skill. Look at the existing tasks and do something different.
   Avoid a famous interview problem in its textbook form; change the rules
   so a memorised answer fails.
2. Write `reference.rs` first: one public function, standard library only,
   roughly 15 to 40 lines. It must never panic on any input the driver can
   produce, so use checked or saturating arithmetic where a value can grow.
3. Write `prompt.md`. Plain words, short sentences. State every rule that
   the reference applies, including each boundary (is the limit itself
   allowed?), each overflow rule, what counts as a character or a separator,
   and what happens on empty input. When a choice could go either way,
   state the choice. Give one or two worked examples, and no signature line.
4. Write `driver.rs`. `public_examples()` holds exactly the prompt's
   examples. `edge_cases()` holds the inputs most likely to catch a slip.
   `random_case()` must reach every rule: keep ranges small, aim values at
   limits (0, 1, the limit, the limit plus one, the type's maximum), and
   build inputs that are mostly valid with one defect, rather than uniform
   noise that fails the first check every time.
5. Write the wrong versions. Each one breaks one rule, the way a model
   would: off by one at a boundary, `str::parse` accepting `+3`, an
   unchecked subtraction at zero, a forgotten overflow rule, checking only
   the final state, a missing sort or dedup, clamping where the rule says
   drop, trimming too much, the wrong rule priority. Look at stored model
   answers under `results/` for real mistakes. Include one nearly right
   version that breaks only a rare rule. Each file starts with a `//`
   comment that names the rule it breaks.
6. Run `admit.py <id>` until it passes, then `build_catalog.py`.

## Checklist (admit.py checks the starred items)

- [*] task.json has every key; `cases` is about 2000.
- [ ] `family` is one of `text`, `numeric` or `state` (the set builder
  groups by it); `subfamily` is a finer label such as `text-parsing`.
  build_catalog.py rejects anything else.
- [*] The reference agrees with itself on public mode and on hidden mode for
  seeds 1 to 5, with no panic and no timeout, and two runs with one seed
  give the same outputs byte for byte.
- [*] The do-nothing stub fails hidden mode.
- [*] At least 6 wrong versions. Each compiles and fails hidden mode on
  every seed 1 to 5. If one survives a seed, make the generator or the edge
  cases stronger. Never delete the wrong version to get a pass.
- [*] At least one wrong version passes public mode, so the examples are
  not the whole test.
- [*] prompt.md has no signature line. No edge case is also a public
  example, and no edge case's whole input is quoted in the prompt. Bare
  constants from the rules (limits, bounds) are allowed.
- [*] reference.rs and the wrong versions use no `unsafe`, files,
  environment, processes, network, threads, include macros, or attributes
  beyond `allow`, `cfg`, `derive`, `inline` and similar.
- [*] Warning, not error: a wrong version that no edge case catches and that
  fails fewer than 5 random cases per 2000; one output that covers more than
  60% of random cases; a hidden run slower than 2 seconds.
- [ ] Every rule in the prose is reached by the generator, and every rule the
  reference applies is in the prose. Read them side by side.
- [ ] The prose can be implemented without guessing. Ask: what does a
  careful reader do with an empty input, a value at the limit, a repeated
  item, a character outside ASCII?
- [ ] Output is deterministic: no HashMap iteration order, no time, no
  addresses.
