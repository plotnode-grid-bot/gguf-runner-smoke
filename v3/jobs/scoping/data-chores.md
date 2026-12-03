# Data chores: what small models can do for recurring data work

Status: scoping note, 2026-12-02. Six benchmark tasks built and admitted (`v3/tasks/`, family `text`, subfamilies `log-line`, `log-block`, `table-row`, `json-record`). No language model was run for any of this.

## The principle

A model never reads data and gives an opinion. Nothing can check an opinion, and private data cannot go to public runners anyway.

Instead the model **writes a small piece of code** from a format description and a few public sample lines: a parser, a validator, an extractor, a normaliser, a query, an aggregation, a redactor, an anomaly rule. A deterministic filter checks that code against ground truth on thousands of inputs. Only accepted code is kept. The accepted code is plain standard-library Rust with no I/O, so it can then run anywhere, including on private data at home, where no model is involved.

This is the same "propose, then prove" loop as the function benchmark. The task kit's runner and judge already compare a candidate with a reference on edge cases plus seeded random inputs. A data chore is a task whose reference is a parser for a real format.

## 1. Taxonomy of data chores

"Filter with a reference" is the check when a trusted implementation exists. "Ground truth without a reference" is what to use for a new format. The strength column is about the no-reference case.

| Chore | What the model writes | Filter with a reference | Ground truth without a reference | Strength without a reference |
| --- | --- | --- | --- | --- |
| Line parser for a log format | `fn(line) -> Option<Record>` | Agrees with the reference parser on held-out real lines and on generated lines, including malformed ones | Real lines are valid by construction (every one must parse); a generator written from the format description; render-then-parse round trip; a handful of lines labelled by a person | Medium to high. Real lines prove the parser is not too strict. Only generated malformed lines prove it is not too lenient (section 3 measures this) |
| Block parser (multi-line report, such as GNU `time -v`) | `fn(text) -> Option<Summary>` | Same as a line parser, with whole files | Same, plus field-order and repeat mutations of real files | Medium. Cross-field rules (header against exit status) are easy to miss in a description |
| Record validator for a schema | `fn(record) -> Result<(), Code>` | Accepts every generated valid record and rejects each generated invalid one with the right code. Invalid records are made by mutating valid ones in known ways (wrong type, sign, leading zero, missing key, duplicate key, broken cross-field rule) | Real records from the emitting system are the valid set. Mutations give the invalid set | High for "accepts what the system writes". Medium for "rejects": only the mutation kinds someone thought of are covered |
| Normaliser or migration between two record versions | `fn(v1) -> v2` (and often `fn(v2) -> v1`) | Agrees with a reference migration on generated and real v1 records | Round trip `v1 -> v2 -> v1` is identity on every real record; field-level laws (a renamed field keeps its value, a new field gets its stated default) | High where the mapping is lossless. A round trip cannot check a lossy step (a dropped field) |
| Field extraction from semi-structured tool output (compiler diagnostics, benchmark tables) | `fn(text) -> Option<Fields>` | Reference parser | Emitter-labelled pairs: many tools print the same data twice (cargo `--message-format=json` and rendered text; llama-bench JSON and markdown). Where the tool can print a structured copy, that is the label | High when the emitter offers a structured copy. Without it, as for a line parser |
| Aggregation or query over records | `fn(&[Record]) -> Summary` | Equals the reference result on generated datasets, including empty, single-row and all-equal ones, and on real datasets | Metamorphic laws: shuffling rows changes nothing; splitting a dataset and merging the two partial results gives the whole result; adding a row moves a sum by that row; a brute-force version over tiny datasets (a few rows, small values) that a person can read | Medium to high. Brute force on tiny inputs is a real reference for the semantics, but it must be written or checked by a person |
| Redaction | `fn(text) -> String` | Planted secret values are gone; every other byte is identical; output is stable when run twice | The same law needs no reference: plant known values (generated tokens, emails, keys) at random places in real text; check they are gone and everything else is byte-identical | High for planted kinds. Blind to secret shapes nobody planted |
| A rule that flags anomalies | `fn(&[Record]) -> Vec<usize>` (flagged rows) | Fires on every planted anomaly; stays quiet on a clean generated set; stated rates (for example at least 99% of planted spikes found, at most 1 false flag per 10,000 clean rows) | Plant anomalies of stated kinds into real clean history; history that was not flagged by people is taken as clean | Medium. Measures recall on planted kinds and false-alarm rate on past data. Says nothing about anomaly kinds nobody planted |
| Format sniffer | `fn(bytes) -> FormatId` | Labelled files | Files whose source is known (the path or the step that wrote them is the label); generated files from each format's generator | High when labels come from where the file was written |
| Differ that reports what changed between two reports | `fn(&old, &new) -> Vec<Change>` | Reference differ on generated pairs | Generate `new` from `old` by applying known edits; the differ must report exactly those edits. Applying the reported changes to `old` must give `new` | High. Both laws are exact |
| (added) Serializer or formatter | `fn(&Record) -> String` | Byte-identical to the emitting tool's output for the same values | Parse-then-render must reproduce every real line byte for byte | High for layout. This is also the second half of the round-trip filter for parsers |
| (added) Line classifier or bucketer | `fn(line) -> Category` | Labelled lines | Category is known from where the line came from (which tool, which step, exit status of the run) | Medium. Labels by origin are coarse |
| (added) Fingerprint for de-duplication | `fn(line) -> Key` | Reference key | Metamorphic: two lines that differ only in volatile fields (timestamps, ids, durations) get the same key; lines that differ in a stable field get different keys. Pairs are made by editing real lines | Medium to high for the volatile fields that were listed |
| (added) Stream framer (split a byte stream into records) | `fn(&str) -> Vec<&str>` | Reference | Concatenating the records gives the input back; every record parses; generated streams with known boundaries | High |
| (added) Unit or time normaliser | `fn(value, unit) -> canonical` | Reference | Inverse round trip; monotonic (bigger in gives bigger out); known fixed points (1 KiB is 1024 bytes) | High |

### Where ground truth comes from without a reference, ranked

| Source | What it proves | Weakness | Strength |
| --- | --- | --- | --- |
| Emitter-labelled pairs (the tool writes the same data as JSON and as text) | Values on real inputs are right | Only as wide as the real sample. Most tools have no structured copy | Highest |
| Real samples are valid by construction | The code is not too strict: every real line must be accepted | Says nothing about leniency or about values | High, and free |
| Round trip with a renderer (`render(parse(line)) == line` on every real line, `parse(render(x)) == x` on generated values) | Nothing is lost or invented while parsing | A parser and renderer that make the same mistake (swap two fields in both) still pass | High for structure, low for meaning |
| A handful of lines labelled by a person | Which field is which | Small coverage. Costs a person a few minutes per format | High per line |
| Generator written from the format description, with planted defects | Strictness: the code rejects what the description forbids | Blind to real variants the description forgot (found twice in this repo, section 3) | Medium to high |
| Metamorphic laws (shuffle, split and merge, idempotence) | Whole classes of logic errors | Only the laws someone wrote | Medium |
| Two or more independently written parsers must agree on thousands of real and generated lines | Catches slips one writer makes and the other does not | Correlated mistakes: both read the description the same wrong way. With models from one family, correlation is likely | Low to medium. Useful to find lines worth labelling, not as proof |

**The strongest reference-free filter** is a panel of four checks that must all pass: (1) every real sample line is accepted; (2) the model also writes the renderer, and parse-then-render reproduces every real line byte for byte; (3) parse-then-render-then-parse is the identity on generated values; (4) a person labels 5 to 10 real lines, chosen to cover each field and each optional part, and the parser matches them exactly. Defect planting from the description is then added for strictness. Disagreement between two independent parsers is used only to pick which lines the person should label.

How much to trust it, honestly: high for "nothing lost, nothing invented, accepts what the system writes"; medium for meaning (the labels pin it only where they reach); low for strictness unless defect planting is added, because real data contains no malformed lines. Section 3 shows this with numbers.

## 2. Formats in this repo that already have a trusted parser and real data

Counts are from the repo as of this commit. "Trusted parser" means code the pipeline already relies on and tests.

| Format | Where the real data is | Samples | Trusted parser (tests) |
| --- | --- | --- | --- |
| llama.cpp server `print_timing` lines (prompt eval, eval, total) | `results/**/*.llama.log`, `results/**/*.stderr.txt` | 2,148 lines in 716 files (822 distinct) | `scripts/metrics.py` (`_PROMPT`, `_EVAL`, `_TOTAL`), `lab/lab_parsers.py` (`_PROMPT_TIMING`, `_GEN_TIMING`) (`scripts/test_metrics.py`, `lab/test_parsers.py`) |
| llama-cli summary footer `[ Prompt: x t/s \| Generation: y t/s ]` | stdout and logs under `results/` | 608 lines | `metrics._FOOTER`, `lab_parsers._CLI_SUMMARY` |
| GNU `time -v` reports | `results/**/*.time.txt` | 509 files (6 killed by a signal), about 23 lines each | `metrics.parse_gnu_time`, `lab_parsers.parse_time_v` |
| `/proc/meminfo` | `results/lab/*/*/raw/probe/meminfo.txt` | 5 files, 294 lines (171 distinct) | `lab_parsers.parse_meminfo` |
| `/proc/<pid>/status` | only `lab/fixtures/proc-status.txt` | 17 lines (a fixture, not a real capture; runs keep only the peaks) | `lab_parsers.parse_proc_status` |
| `lscpu` | `results/lab/*/*/raw/probe/lscpu.txt`, fixture | 5 files + 1 | `lab_parsers.parse_lscpu`, `parse_cpu_flags` |
| llama.cpp `--help` text | `results/lab/*/*/raw/probe/help-*.txt`, fixtures | 20 files + 4 | `lab_parsers.parse_help_flags`, `parse_help_choices`. The parsed output is stored next to each file as `flags-*.json` (20): ready-made labelled pairs |
| llama-bench JSON | `results/lab/**/raw/{threads,bigmodel}/*.stdout.txt`, fixture | 31 files | `lab_parsers.parse_bench_json`, `summarize_bench` (parsed copies in `threads.json`, `bigmodel.json`) |
| llama-batched-bench JSONL and markdown table | `results/lab/*/*/raw/batched/pl*.stdout.txt`, `lab/fixtures/batched.{jsonl,md}` | 18 JSONL rows + 2 fixture rows; markdown only in the fixture (2 rows) | `lab_parsers.parse_batched_jsonl`, `parse_batched_md`. JSONL and markdown are two prints of the same data: emitter-labelled |
| llama-server `/completion` JSON | `lab/fixtures/server-completion-*.json`, `results/lab/46936071764/qwen35-9b/server.json` | 2 + 1 | `lab_parsers.summarize_completion` |
| llama-cli stdout with echoed prompt | `results/lab/**/determinism/*.stdout.txt`, fixtures | 20 + 3 | `lab_parsers.extract_completion` |
| cargo `test result:` lines | `results/**/*.test-out.txt` (420), `*.check.txt` (114) | 443 lines | `scripts/grade_rust.py` `count_cargo` |
| rustc rendered diagnostics | same files | 2,281 header lines, 129 distinct headers, 452 distinct header plus next-line pairs | **none**. `v3/eval/diagnostics.py` reads cargo JSON only, and no cargo JSON is stored under `results/` |
| `metrics.jsonl` records | 19 files under `results/` | 354 records, 2 shapes (12 or 18 keys) | written by `scripts/rank.py` `write_jsonl`; **no validator** |
| `*.grade.json`, `leaderboard.{json,md}` | `results/` | 314 grades, 27 leaderboards | written by `scripts/grade_rust.py`, `scripts/rank.py` |
| cargo-mutants missed lines | `v3/realwork/data/missed_*.txt` | 211 lines, paired with 208 records in `data/tasks.jsonl` (file, line, column, function, replacement) | `v3/realwork/extract_tasks.py` (reads `outcomes.json`) |
| Judge result line `CHECKER_RESULT {json}` | only in tests (no stored run output in `results/` yet) | test fixtures | `v3/eval/checker_output.py` |

Two small findings from the inventory: the fixture `lab/fixtures/time-v-killed.txt` puts a tab before `Command terminated by signal 9`, while all 6 real killed reports in `results/` have no tab there. And `metrics._LOAD` looks for a `load time =` line that appears in none of the 716 stored logs.

## 3. The six benchmark tasks

All six are in the v3 task format, family `text` (the suite has three families; these are data chores inside `text`), standard library Rust, each derived from a real format above. Each `edge_cases()` holds real lines from this repo (all public already) next to hand-made killers, and each `random_case()` builds realistic lines with at most one planted defect, including the malformed ones a lenient parser accepts (tabs, trailing space, carriage return, leading zero, plus sign, wrong decimals, overflow, wrong case, extra or missing fields). All pass `python3 v3/taskkit/admit.py <id>`.

| Task | Real format | Real samples in `edge_cases` | Wrong versions | Weakest wrong version, mismatch rate (seeds 1 to 5) |
| --- | --- | --- | --- | --- |
| `llama_timing_line` | llama.cpp `print_timing` line | 6 real lines + 5 damaged real lines | 11 | `any_decimal_digits` 0.0039 |
| `gnu_time_block` | GNU `time -v` report | 3 real files (one killed by signal 6) + 8 damaged copies | 12 | `signal_any_range` 0.0063 |
| `rustc_diag_header` | rustc header and `-->` location line | 26 real pairs | 14 | `zero_position_ok` 0.0019 |
| `proc_mem_line` | `/proc/meminfo` and `/proc/<pid>/status` line | 20 real meminfo lines + 17 fixture lines | 11 | `paren_any_case` 0.0024 |
| `batched_bench_row` | llama-batched-bench markdown row | 20 rows printed from the real JSONL + 4 fixture rows | 11 | `trims_all_whitespace` 0.0034 |
| `metrics_record` | one `metrics.jsonl` record, as key and raw value pairs | 11 real records of different shapes | 12 | `id_any_case` 0.0043 |

Every weakest version is also caught by at least one edge case. Numbers are outputs scaled to integers (hundredths, thousandths) because the suite bans floats.

### Proof on this repo's own data: `crosscheck_real.py`

`python3 v3/jobs/scoping/crosscheck_real.py [--wrong]` builds each task's reference and runs it over every real sample in the repo, comparing with the trusted Python parser.

| Task | Real inputs | Disagreements | Compared against |
| --- | --- | --- | --- |
| `llama_timing_line` | 822 distinct lines | 0 | `metrics.py` and `lab_parsers.py` regexes |
| `gnu_time_block` | 509 files | 0 | `metrics.parse_gnu_time` |
| `proc_mem_line` | 300 lines | 0 | `lab_parsers.parse_meminfo`, `parse_proc_status` |
| `batched_bench_row` | 24 rows | 0 | `lab_parsers.parse_batched_md`, values from the JSONL |
| `rustc_diag_header` | 390 header plus next-line pairs | 0 (level and code only) | a plain regex; no trusted parser exists |
| `metrics_record` | 354 records | 0 (all accepted) | the fact that every real record is valid |

This check paid for itself. The first rustc spec, written from the format as commonly described, said a location is `path:line:column` with both numbers at least 1. Real stored output has `--> /rustc/<hash>/library/core/src/str/mod.rs:27` (no column) and `.../option.rs:598:0` (column 0). The spec, reference and edge cases were fixed, and the old rules are now two wrong versions (`column_required`, `column_from_one`). Writing a spec from a description and checking it only with a generator from the same description would have missed both.

### How much does real data catch on its own?

`--wrong` runs all 71 wrong versions over the same 2,399 real inputs.

| | Wrong versions caught |
| --- | --- |
| Differ from the reference on at least one real input | 8 of 71 |
| Reject at least one real input (needs no reference: real inputs are valid) | 6 of 71 |
| Caught only by generated malformed inputs and hand-made edge cases | 63 of 71 |

Real data is clean: it was written by the tool, so it never holds a leading zero, a tab, a wrong case or an overflow. A lenient parser looks perfect on it. So for this job family the filter must always include generated defects, and real data is there to prove the parser is not too strict and that the spec matches reality.

## 4. Design: two job types

### (a) "Write the parser for this format" where a reference exists

Use: port and harden parsers the system already has, and get a fast native version that runs anywhere; measure which models can do it.

- **Task record:** a normal v3 task (`task.json`, `prompt.md`, `reference.rs`, `driver.rs`, `wrong/`). `reference.rs` is a Rust version of the trusted parser, admitted only after `crosscheck_real.py` shows zero disagreements with the trusted parser on every real sample. `edge_cases()` holds held-out real lines; `public_examples()` holds the two sample lines quoted in the prompt. A `data` task also records, in a comment at the top of `driver.rs`, where its real lines came from.
- **Prompt outline (protocol `v3-whole-fn-1`, about 600 to 900 tokens):** what the code is for in one sentence; the exact line shape as a numbered list (which characters, which separators, what may and may not follow); number rules (sign, leading zero, decimals, overflow); cross-field rules; what to return; two sample lines with their outputs; the signature line added by the prompt builder.
- **Acceptance:** the existing evaluator, unchanged: compile, runner in a sandbox, judge against the reference on edge cases (real lines included) plus 2,000 seeded generated lines. A candidate passes only with zero mismatches.
- **Trust story:** model text is untrusted data. It is compiled offline and run in the sandbox that holds only the runner binary (no network, no secrets, read-only root, limits). The source scan bans files, environment, processes, network and threads, so the accepted function can only compute. The inputs (real lines and generated lines) are only data. Real lines used here are already public. The reference never enters the candidate's build. An accepted parser is used at home by linking it into a small trusted program that does the reading and writing; private data is passed to it as a string and never leaves the machine.
- **First experiment, one CI job:** the 6 tasks of section 3, models `qwen35-4b` and `qwen35-9b` on arm64, 4 samples each: 48 generations per model, at about 400 tokens each and the measured 7 generated tokens per second realised for the 9B with 4 slots, about 45 minutes for the 9B and less for the 4B, inside one `v3-run.yml` run (`-f tasks=llama_timing_line,gnu_time_block,rustc_diag_header,proc_mem_line,batched_bench_row,metrics_record -f samples=4`). Evaluation is under a minute per task. Report pass@1 and pass@4 per task, and for each failure, which wrong version it behaves like (same judge mismatches on the first failing cases), which tells which rule small models drop. Needs the lead to rebuild `catalog.json` first.

### (b) The same where no reference exists

Use: a new format from the owner's systems, described in prose, with some real sample lines, and no trusted parser yet.

- **Task record:** `format.json` with: `id`; the prose description; `signature` of the parser and of the renderer (`fn parse(&str) -> Option<R>`, `fn render(&R) -> String`); `samples_public` (2 to 5 scrubbed lines shown to the model); `samples_real` (hundreds of real lines, kept by the evaluator, scrubbed or generated-lookalike if the real ones are private); `labels` (5 to 10 real lines with expected `Debug` output, written by a person); `defects` (the list of defect kinds the description forbids, each a small edit: add a tab, add a sign, duplicate a field, and so on); `value_ranges` for the record generator.
- **Prompt outline:** the same as (a), plus a second function: "also write render, which prints a record back in exactly this format". Both functions in one reply, about 1,000 tokens.
- **Acceptance (the panel from section 1), all must pass:**
  1. every line in `samples_real` parses to `Some`;
  2. `render(parse(line)) == line` byte for byte for every real line;
  3. `parse(render(r)) == Some(r)` for 2,000 generated records `r`;
  4. exact match on every labelled line;
  5. every planted defect from `defects`, applied to real lines, gives `None` (only defect kinds the description clearly forbids are listed).
  Two accepted candidates from different models are then run against each other on all real and generated lines; any disagreement sends the shortest disagreeing line to a person for one more label, and the panel runs again. When two independent candidates agree everywhere and pass the panel, the better-reviewed one becomes the reference, and the format moves to job type (a).
- **Trust story:** as in (a). The panel is trusted code (the runner calls parse and render; the judge checks the laws). Private lines never go to public runners: the public samples and the real-sample pool are scrubbed or replaced by generated lookalikes, and the final parser is then checked at home against the private data with the same panel, run locally.
- **First experiment, one CI job:** pretend `metrics.py` and `lab_parsers.py` do not exist and run job (b) on two formats from section 2 where the answer is known: llama `print_timing` lines and `/proc/meminfo` lines. 2 formats, 2 models, 4 samples each: 16 generations, about 30 minutes for the 9B. Then score the panel itself: for every reply, compare the panel's verdict with the trusted-reference verdict from job (a). The panel's false-accept count is the number that says how far a reference-free filter can be trusted. Our 71 wrong versions can be scored the same way before any model runs (they need renderers added, which is mechanical for most of them).

## 5. Limits

This family covers chores where the answer is a fixed function of the input. It cannot cover anything that needs judgement about meaning: "why did this run get slower", "which commit caused this", "is this log normal", "summarise last night's failures". A model's answer to those cannot be checked, so it is never accepted. The nearest checkable substitute for each: for **root cause**, a bisect script or a differ between a good and a bad run, both checkable, with a person reading the narrowed result; for **"is this normal"**, an anomaly rule with stated detection and false-alarm rates on planted and historical data; for **summaries in prose**, a deterministic report (counts, top failing tasks, new failures since yesterday) built by an accepted aggregation and a fixed template, so the words are fixed and only the numbers move; for **classifying free-text errors**, a classifier whose categories come from where the line was produced, plus a fingerprint so that identical errors group together; for **schema inference from examples**, a validator the person then confirms, with every real record accepted and planted violations rejected. Two further limits are real: a spec written from a description can be wrong about the real format (this happened twice here), so real samples must be in every filter; and the filter is only as strict as the defects someone planted, so leniency nobody imagined is not caught.
