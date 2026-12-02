# Scoping study: what recurring work in the Sawbones project can small models do?

Date: 2026-12-02. Status: study only. No language model was run. Everything below was read from, or measured on, a scratch copy of the public repo `rafe-walker/sawbones-labs` at commit `c8c5bbb`. Timings come from a 2 vCPU machine (the runner has 4, so expect CPU-bound steps to be up to 2x faster there).

Rule kept throughout: the model writes something, a deterministic check decides. A model never reads private data and gives an opinion.

## 1. What the project is

Sawbones is a portable test bench that an AI agent operates over MCP. A safety layer (the Interlock) sorts every action into a hazard class, and only a person's physical act can approve a hazardous write. Status is "P0": software built and tested in simulation, nothing run on real hardware. It is a Rust workspace (toolchain 1.97.0, Apache-2.0) with 17 crates and about 55,000 lines of Rust.

### 1.1 Crates (one line each)

| Crate | Lines | `#[test]` | `no_std` | What it is for |
| --- | --- | --- | --- | --- |
| sawbones-approvals | 2,118 | 41 | yes | Signed, replay-proof approvals (Ed25519 over one fixed byte layout, counter, expiry) |
| sawbones-bench | 437 | 2 | no | Instruction-count benchmarks for the safety crates (run under valgrind in CI) |
| sawbones-busguard | 3,277 | 55 | yes | Pure state machine that passes a Modbus RTU frame only if it was approved |
| sawbones-interlock | 5,104 | 47 | yes | The interlock state machine as a pure function |
| sawbones-isolation | 2,744 | 40 | no | Typed graph of ground domains and a checker for unintended ground paths |
| sawbones-mcp | 2,495 | 14 | no | Read-only MCP tools served over stdio; results are a host summary plus a handle, outside text fenced |
| sawbones-modbus-encode | 880 | 8 | yes | One typed bus-write action, one exact RTU frame, one action digest |
| sawbones-module-protocol | 5,173 | 60 | yes | Wire protocol between supervisor and modules: frames, versions, checksums, sessions, signed identity |
| sawbones-plugin-host | 4,873 | 54 | no | Runs zero-import WebAssembly decoder plugins in a sandboxed child process |
| sawbones-policy | 7,025 | 91 | no | Hazard-class policy engine: classifies typed effect requests, a pure function |
| sawbones-reading | 1,562 | 38 | no | Typed reading with provenance, trust tier, fenced outside text |
| sawbones-redteam | 3,817 | 70 | no | Test-only: loads the attack catalog, checks schema and ratchet, runs attack tests |
| sawbones-regmap | 2,522 | 40 | yes (core) | Register maps in TOML, run by a total decoder that gives exact decimals, no floats |
| sawbones-sim-modules | 2,673 | 39 | no | Simulated modules and seeded, named fault scenarios on an in-memory link |
| sawbones-solar-assistant | 4,279 | 76 | no | Read-only ingest of Solar Assistant MQTT telemetry into readings |
| sawbones-supervisor | 4,985 | 62 | no | Module registry, link timeouts, heartbeat, the one write path, taint latch |
| sawbones-trust-root | 1,497 | 24 | yes | Main-loop logic of the interlock controller, written against a hardware trait |

Test counts are `#[test]` attributes in `src/` and `tests/` combined (about 760 in all, plus 41 doc-example fence lines, so roughly 21 doc examples).

### 1.2 Other directories

| Dir | What it holds |
| --- | --- |
| `plugins/sample-decoder` | One hand-written `no_std` WebAssembly decoder (115 lines, canonical ABI written by hand). Its own workspace, built for wasm32 in CI only. |
| `firmware/trust-root` | The RP2350 firmware image (builds as a host stub here). |
| `fuzz/` | cargo-fuzz project (nightly): 4 targets, 38 seed files, and a seed generator `examples/gen_seeds.rs`. |
| `redteam/` | Attack catalog as data: 4 TOML lanes, 127 cards, plus a test per blocked card. |
| `data/register-maps/` | One invented device map (152 lines, 10 registers). Real vendor maps are private by rule. |
| `standards/hws/0.1/` | Hardware Write Safety draft standard: 56 requirement records (`requirements.toml`), a hand-kept evidence table in the README. |
| `ci/` | 12 Python checkers and 8 shell scripts (see 1.4). |
| `docs/`, `research/` | Design document, roadmap, decision log, threat model, regression table, six research rounds. |

### 1.3 Existing test, fuzz, red-team, conformance and data assets

| Asset | Count and place | What decides |
| --- | --- | --- |
| Unit and integration tests | about 760 `#[test]`, 17 crates | `cargo test --workspace --locked` |
| Exhaustive and oracle tests | `crates/sawbones-policy/tests/properties.rs`: all 5x5x2x5x11 = 2,750 combinations of write-map facts checked against an independently restated rule (`oracle_write_rank`) | exact equality with the oracle |
| Pinned wire vectors | `crates/sawbones-module-protocol/tests/pinned.rs` (golden encodings), `roundtrip.rs`, `malformed.rs`, `fuzz.rs` (seeded) | byte equality |
| Fuzz targets | `fuzz/fuzz_targets/`: `approvals_message`, `busguard_modbus_rtu`, `module_protocol_frame`, `world_text_fence`. Seeds: 5, 8, 17, 8 files | no panic plus a round-trip assertion in the target |
| Red-team catalog | `redteam/catalog/*.toml`: 127 cards: 30 blocked, 55 partial, 42 gap. Per lane: injection 9/13/9, bus 11/6/12, supply chain 6/9/15, interlock hardware 4/27/6 | the ratchet in `crates/sawbones-redteam/tests/catalog.rs` (see 2.4) |
| Attack tests | 59 `redteam_*` test functions in `crates/sawbones-redteam/tests/` | pass/fail on the real crates |
| Plugin conformance | `crates/sawbones-plugin-host/tests/conformance.rs` plus `conformance/harness.rs`: 11 checks (imports, determinism, bit flips, truncation, extension, effects, no strings, snapshot, fuel quota, memory quota, manifest text), negative controls, 4 golden files (`golden/*.txt`) compared on x86_64 and aarch64 | harness verdict plus golden equality |
| Regression rule | `docs/REGRESSIONS.md`, `ci/regression_guard.py`: every bug gets a `regression_<issue>_<name>` test | CI |
| Mutation testing | `.github/workflows/mutants.yml`: cargo-mutants 27.1.0 on 5 crates only (interlock, policy, busguard, approvals, module-protocol), sharded, informational | `ci/mutants_summary.py` |

### 1.4 What CI runs

Workflows: `ci` (fmt, clippy `-D warnings`, `cargo test --workspace --locked` on two OSes, the `no_std` build for thumbv8m, rustdoc, llvm-cov coverage (informational), no-test-keys-in-firmware, sample plugin built for wasm32 and run in the host, no build output committed, cargo-deny), `mutants`, `fuzz` (nightly, cargo-fuzz 0.13.2, time-boxed), `bench` (valgrind callgrind, baseline in `ci/bench_baseline.json`), `codeql`, `links`, `lint-workflows` (zizmor), `protected-paths`, `regression-guard`, `scorecard`, `standards` (`ci/check_standards.py`), `supply-chain`, `typos`, `pages`. Scripts in `ci/`: `check_no_std.sh`, `check_build_code.py`, `check_charge_pump.py`, `check_typosquat.py`, `coverage_summary.py`, `mutants_summary.py`, `regression_guard.py`, `bench.py`.

Note: `regmap`, `modbus-encode` and `trust-root` are `no_std` crates that are not in the mutants matrix. A real gap in coverage of the mutation job, and a free source of tasks (see 3.1).

### 1.5 Structured data and logs the system produces or will produce

Detailed in section 3. In short: raw MQTT captures (JSON lines), reading records, capture summaries, binary module frames and 15-byte log entries, MCP tool results (text with fenced outside text), conformance golden files, cargo-mutants output, llvm-cov JSON, callgrind counts, libFuzzer output, the catalog TOML and its generated summary table, the standards TOML. A hash-chained knowledge log is designed but not built.

## 2. Candidate job types

Prompt sizes are estimates at 3.5 characters per token from real files. "Executes model code" means a model-written Rust or Python body would run, so it needs the sandbox. "Data only" means the model writes text that a trusted tool parses.

### 2.1 Mutant-killer tests on the pure crates

- Model writes: one `#[test]` that passes on the real code and fails on one surviving mutant. This is the job type that already exists end to end in `v3/realwork/`.
- Filter: `v3/realwork/accept.py` (compile, passes 3-5 times on real code, whole crate suite still passes, fails on the mutant as a test failure, probe shows the test reached the function).
- Tasks today (counted by `cargo mutants --list -p <crate>`): approvals 144, busguard 194, interlock 115, modbus-encode 118, module-protocol 330, regmap 282, trust-root 100. Total 1,283 for the seven `no_std` crates; policy 264, isolation 137, reading 221 more among the others.
- Survivors (measured with full runs, 2 workers): regmap 26 missed of 282 (224 caught, 31 unviable, 1 timeout), 7 minutes; modbus-encode 8 missed of 118 (87 caught, 18 unviable, 5 timeouts), 4 minutes. That is 9 to 10 percent of viable mutants. The other five crates have not been run here. If the same rate held, the seven `no_std` crates hold about 100 survivors. That figure is an estimate. The project's own CI already runs the other crates weekly and publishes the missed list, so those tasks can be taken from there.
- Prompt size: for the 26 regmap survivors, median 736 tokens, p90 1,268, max 1,589, all inside a 2,500 budget (`extract_tasks.py --stats`).
- Seconds per check: 4.3 to 6.1 s for an accepted test (build 0.9 to 2.2, three repeats 0.6 to 0.8, suite 1.4 to 1.6, mutant build and run 1.0 to 1.4). A test that fails on the real code is rejected after 1.1 s. A cold crate build is about 30 s.
- Unfair for a small model: (a) equivalent mutants, where no test can tell. Reading the regmap list I found at least three that look equivalent: an `|` to `^` where the low bits are always zero, a `<` to `<=` on a value that cannot be zero, and a `<` to `<=` that only differs after an overflow that cannot happen with zero. These need a triage step (the existing `triage.py` drops some classes; an equivalence check by exhaustive small-domain search would drop more). (b) Mutants in `const fn` (6 of the 26 regmap survivors; 21 `const fn` in regmap, 12 in modbus-encode, 29 in busguard, 33 in module-protocol). See the finding in 5.2: the probe check fails for them. (c) Mutants in `Display` and `Debug` impls (4 of 26) are fair but dull. (d) Mutants that need a hand-built binary frame with a valid checksum (busguard, module-protocol) are hard.
- Executes model code: yes, tests. Needs the sandbox the repo already has.

### 2.2 Register-map extraction (two extractions must agree)

- Model writes: a register map in TOML (data) from prose that describes a device (a table of names, addresses, widths, types, scales, units, ranges).
- Filter: the real loader `RegisterMap::from_toml` (strict: unknown keys, floats, overlaps, bad widths are refused), then decode agreement. A reference map drives the prose; both maps decode the same random raw register blocks (`decode_block`) and must give identical exact decimals, units and access flags. Everything is in `crates/sawbones-regmap/src/map.rs` and `tests/maps.rs`.
- Tasks today: 1 real example map (10 registers). Real vendor manuals are private by project rule, so the supply of real tasks is zero. A generator can make any number: build a random map from a seed, render it as a table in prose, ask for the TOML. That is a synthetic benchmark, not real work. It tests table-reading and format discipline. The value to the project is indirect (it proves the loader is hard to fool). A real-work version would take a private manual on the owner's own machine; this study does not propose that.
- Prompt size: the example map is about 830 tokens; a prose table of 10 registers is about 400 tokens; 20 registers fits.
- Seconds per check: loader plus decode comparison is milliseconds (the regmap test binary runs 29 tests in 0.02 s). The build is done once.
- Unfair: wide types with word and byte order (u64 over four registers), scale and offset with negative values, one-based against zero-based addresses (the example map uses one-based on purpose).
- Executes model code: no. Data only. The trusted loader parses untrusted text. This is the safest job type here.

### 2.3 Function tasks with an oracle inside the project

- Model writes: one public function, standard library only, from prose rules (the existing `v3/tasks` format).
- Filter: the existing runner and judge programs, with the reference taken from the crate's own code or restated oracle. Sources found: the policy rank rule (`oracle_write_rank`, exhaustive over 2,750 combinations), the Modbus RTU frame parser and CRC (`busguard/src/frame.rs`, golden vectors, fuzz target with a round-trip assertion), the decimal parser and formatter (`regmap/src/decimal.rs`, round-trips), multi-register word assembly (`Codec::raw`, `words_for_raw`), the 15-byte log entry codec (`module-protocol/src/message.rs`), the topic and unit parsers (`solar-assistant/src/topic.rs`, `units.rs`), the ratio monitor and gap summary (`ratio.rs`, `summary.rs`), backoff delays.
- Tasks today: about 20 pure functions are cleanly specifiable (see the list in section 7; 13 are written out). Each yields many cases from random inputs, and the oracle is exhaustive for the rank rule.
- Prompt size: prose of 250 to 600 tokens plus the signature. Not code from the project.
- Seconds per check: one build of two small crates and a run of a few thousand cases, a few seconds (the v3 admission path; not re-measured here).
- Unfair: rules that depend on private types of the project, which is why each task must be restated in plain prose; and rules with many interacting floors (the rank rule has 4 inputs and 2,750 combinations; a prompt must list the whole table).
- Executes model code: yes (a standard-library function), inside the existing sandbox.

### 2.4 Red-team cards: tests for partial and gap entries

- Model writes: a test for a card that is `partial` or `gap`. 97 cards qualify (55 partial, 42 gap). The card text is the prompt: average about 380 tokens without the source URLs.
- Filter that exists: the catalog ratchet (cards parse, ids unique, a blocked card names a test that exists and is not ignored, a non-blocked card carries a tracking issue, the summary table is current). That checks structure, not truth.
- Filter that would be needed: a test that passes on main and fails when the guarding code is mutated. That is the mutant-killer filter again, pointed at the function a card names.
- Problem: a `gap` card describes a defence that does not exist yet, and its `test` field often says "add function X, then test it". A test written for it fails today, so it cannot be accepted by "passes on real code". It is a specification-to-implementation task, bigger than a function task. `partial` cards are fairer where part of the property already holds.
- Tasks today fit for a test-only job: only the subset of `partial` cards whose missing half is already enforced. I did not count it; it needs a reading of each card by a person.
- Unfair: almost all of them for a 2B to 9B model. Cards cross several crates and need the test support module (`tests/support/mod.rs`).
- Executes model code: yes.

### 2.5 Requirement ids without a linked test

- Facts: 56 HWS requirement ids in `standards/hws/0.1/requirements.toml`. The README evidence table (hand-kept) says 39 met in simulation, 13 not yet, 4 to verify. No test or source file cites a requirement id (0 matches for `HWS-` in `crates/`, `redteam/`, `docs/`); the link is a prose table.
- A mechanical job exists only in a narrow form: "name a test for each id" can be checked for existence (the test is in the tree), but whether it proves the requirement is a judgement, and a model must not judge. So the model would write a new test and the filter would be the mutant filter on a function the id names. The ids do not name functions. Value is high, fairness low, filter weak.
- Rank: not recommended as a model job. Better as a one-off script that adds `// HWS-xxx` tags, done by a person. Executes model code: yes if tests.

### 2.6 Fuzz seed writing

- Model writes: seed inputs (hex bytes) for a fuzz target. Data only; the target is trusted code.
- Filter: a trusted instrumented run of the existing target logic (or an ordinary test wrapper) that checks no panic, the round-trip assertion, and measures new lines covered against the current corpus (the repo already runs `cargo llvm-cov`).
- Tasks today: 4 targets with 38 seeds. About five parsers have no target yet (decimal parse, the TOML loader, the Solar Assistant topic and payload parser, the raw capture line, the plugin admission check), so the task count is about 9 targets once written.
- Prompt: 300 to 900 tokens (the target source plus a line of format description).
- Seconds per check: not measured. The fuzz workflow needs nightly and `cargo-fuzz`; a stable-Rust wrapper that replays seeds under llvm-cov is the cheap way. Estimated seconds, not measured.
- Unfair: formats with checksums or signatures (module frames carry a CRC), where a model cannot compute the check bytes by hand. A seed that needs a checksum is better written as a function (that is a 2.3 task).
- Executes model code: no, if the model writes bytes only.

### 2.7 Plugin decoders against the conformance suite

- Model writes: a decoder from a frame description. Two forms: (a) a `no_std` WebAssembly component, as in `plugins/sample-decoder` (the hand-written canonical ABI makes this unfair; the sample is 115 lines of `repr(C)` layout code); (b) a plain Rust function `decode(frame) -> result` with the same behaviour, compared with the reference decoder (the form in 2.3).
- Filter: for (a) the conformance harness (`conformance.rs`, 11 checks, golden files) and the host. For (b) the v3 judge.
- Tasks today: conformance subjects built in the repo are the sample plugin, two WAT fixtures (`wat-checked5`, `wat-echo-len`) and two regmap decoders (holding and input). That is 4 golden files. With a generator over register maps, unlimited for form (b).
- Prompt: 400 to 900 tokens.
- Seconds per check: the wasm path needs the wasm32 target and the wasmtime host build. This machine has only the thumbv8m target installed, so I did not run it. Not measured.
- Unfair: (a) completely for small models; (b) fair.
- Executes model code: yes. For (a) twice sandboxed (the host sandboxes the wasm).

### 2.8 Classification tables

- Fact: the hazard classes (5 classes, 5 setting kinds, 5 trust tiers, 11 bus fact combinations) are small enough to check exhaustively. The policy crate already does (2,750 combinations).
- Job: model writes the classify function from prose; judge compares with the oracle on all combinations. Already counted under 2.3 as the rank rule. Any new table (for example the interlock's state and event pairs, or the busguard block reasons) adds a task. Interlock has an `Event` enum and exhaustive state tests (10 million steps in its own safety tests).
- Executes model code: yes.

### 2.9 Documentation examples that must compile

- About 21 doc examples exist, run by `cargo test --workspace` (doc-tests are included). About 390 public functions exist in the 11 largest crates, so most have no example.
- Model writes: a `///` example for one public function. Filter: it compiles and passes (`cargo test --doc -p crate`), and it fails on a mutant of the function (to stop trivial examples).
- Value: low (documentation). Effort: low once 2.1 exists, since the mutant filter is reused. Executes model code: yes.

### 2.10 Parsers and summarisers for logs and traces

Covered in section 3. The job is "write a function that parses or summarises format X", checked against the crate's own parser on generated inputs. It is the same machinery as 2.3.

### 2.11 Things that look like candidates but are not

- Deciding whether a red-team card's status is right, or whether a test "really proves" a requirement: a judgement. Excluded by the rule that a model is never a judge.
- Reading real logs from a bench and giving a diagnosis: there are no real logs yet (nothing has run on hardware), and it would be an opinion.
- Writing firmware or the safety state machines: the mistakes are costly and the checks are the project's own long exhaustive tests. A person must review. Not a job for this system.

## 3. Data and log analysis

Rule: the model writes a parser, validator, query or summariser. A checker with ground truth decides. It never reads private data.

| Format | Where | Reference (ground truth) | Samples the system can make | Enough today? |
| --- | --- | --- | --- | --- |
| Raw capture, one JSON object per line: `received_at`, `topic`, `payload`, `retained`; `#` lines are comments | `solar-assistant/src/raw.rs`; `sa-tap record --raw-log` | serde type `RawMessage` and the reference parser `parser.rs` | `tests/fixtures/synthetic-raw-capture.jsonl`, 1,077 lines, all invented; a seeded generator is easy | Yes |
| Reading records (typed value, unit, provenance, trust) | `sawbones-reading`, `sa-tap record` | round trip through serde and the reading type | from the parser run on the fixture | Yes |
| Capture summary: series seen, counts, min, max, retained, gaps (up to 50 listed, 10,000 series) | `solar-assistant/src/summary.rs`, `sa-tap replay` | `SummaryBuilder` | any capture | Yes. A good task: "summarise lines into counts, ranges and gaps" |
| Twin-input ratio report | `ratio.rs`, `sa-tap ratio` | the pure function | any two series | Yes |
| Module wire frames and the 15-byte log entry (u32 index, u64 tick, u8 level, u16 code, big endian; codes only, no text) | `module-protocol/src/message.rs`, `frame.rs`, `wire.rs` | crate codec, golden vectors in `tests/pinned.rs` | `sawbones-sim-modules` produces seeded traces with named faults (bit flips, truncation, loss, replay, babbling) | Yes. The best binary format here |
| MCP tool results: host lines first, then fenced outside text, a byte budget of 4,096 for outside text and 8,192 for host text | `sawbones-mcp/src/envelope.rs` | the `Envelope` builder; tests in `tests/` | the simulated bench | Partly: there is no schema file, only code and tests |
| Conformance golden files (4 text files) | `plugin-host/tests/conformance/golden/` | the harness that blesses them | rerun the harness | Partly: format is internal |
| cargo-mutants output (`missed.txt`, `outcomes.json`) | `ci/mutants_summary.py` | cargo-mutants' own `outcomes.json` | run it (7 minutes for regmap here) | Yes. I produced real data; the reference script is the checker |
| llvm-cov JSON summary | `ci/coverage_summary.py` | llvm's schema and the script | `cargo llvm-cov` in CI | Yes |
| callgrind instruction counts and `bench_baseline.json` | `ci/bench.py` | the script and the baseline | valgrind in CI | Yes, but needs valgrind |
| libFuzzer run output | `fuzz.yml` shell summary | none besides the shell | CI | No (no reference parser) |
| Attack catalog TOML and the generated summary table (counts per lane and status) | `redteam/catalog`, `crates/sawbones-redteam/tests/catalog.rs` | the crate's loader; the README table is a fixed expected output | the 127 cards | Yes. A good task: "compute the summary table from the TOML" |
| Standards TOML records | `ci/check_standards.py` with its own tests `ci/test_check_standards.py` | the checker | mutate a record (the tests already do) | Yes. A validator can be checked on valid and corrupted copies |
| Interlock and bus-guard events, supervisor decisions | in memory (`Event`, `TrustRootEvent`); no text format | none | seeded scenarios | No text format yet. Later |
| Hash-chained knowledge store log | designed in `docs/project-document.md`; not built | none | none | Not yet. A format with a public genesis block and signed checkpoints would give strong ground truth (verify the chain) once it exists |

Which formats have enough ground truth today: raw capture, capture summary, ratio report, module frames and log entries (best), reading records, cargo-mutants output, llvm-cov JSON, the catalog TOML and its summary, the standards TOML. These are enough to build parser, validator and summariser tasks now.

## 4. Ranking by value per effort

Scoring: value is how much the project gains if the output is accepted. Effort is the work to put the job on the runner.

| Rank | Job | Filter | Tasks available | Executes model code | Value | Effort |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Mutant-killer tests on the `no_std` crates (2.1) | `v3/realwork/accept.py` unchanged | 1,283 mutants in 7 crates, about 100 survivors (34 measured in 2 crates) | yes (tests) | High: a recurring, real test gap list in a safety project | Low: run `cargo mutants`, `extract_tasks.py`, point the target at the repo. Two small fixes first (5.2) |
| 2 | Function tasks with a project oracle, including parsers and codecs for the log formats (2.3 and section 3) | v3 judge and runner; reference from the crate | about 20 specifiable functions today; unlimited cases | yes (function) | Medium: grows the benchmark with a domain-shaped suite; the same model also gets tested on format-parsing skill | Low to medium: write prose, driver, reference, wrong versions per task (the kit exists) |
| 3 | Register-map extraction from prose (2.2) | `RegisterMap::from_toml` plus decode agreement | 1 real map; unlimited from a generator | no (data) | Medium: no execution risk; tests table-reading | Medium: a generator, a prose renderer, a small checker program |
| 4 | Fuzz seeds (2.6) | coverage delta plus no crash | about 9 targets | no | Medium | Medium: stable-Rust replay wrapper with coverage |
| 5 | Plugin decoder as a function (2.7b) | v3 judge with a regmap-derived reference | unlimited | yes | Low to medium | Low once 2.2's generator exists |
| 6 | Doc examples (2.9) | `cargo test --doc` plus mutant | about 380 functions | yes | Low | Low |
| 7 | Red-team tests for partial cards (2.4) | mutant filter on the named function | unknown subset | yes | High but unfair | High: needs a person to pick cards |
| 8 | Requirement ids (2.5) | none that is mechanical | 17 ids not fully met | yes | High but not checkable | not recommended |

Best three: 1, 2 and 3. Reason: 1 reuses a proven pipeline on a new target and produces tests a human reviewer wants; 2 reuses the task kit and gives a domain suite whose truth comes from the project's own oracles; 3 is the only job here with no model code to run, so it is the safest first step in a new area.

## 5. Hand proof of the best filter (mutant killers)

### 5.1 Setup and commands

Steps (all in scratch directories, nothing committed to the other project):

```
cd w20-sawbones
cargo mutants -p sawbones-regmap --jobs 2 --timeout-multiplier 4 \
  --minimum-test-timeout 20 --output /tmp/mut-regmap --no-shuffle      # 7 min, 282 mutants
python3 v3/realwork/extract_tasks.py --mutants-out /tmp/mut-regmap/mutants.out \
  --src w20-sawbones --out /tmp/regmap-tasks.jsonl --stats              # 26 records, all fit budget
cp -a w20-sawbones /tmp/acc-work                                        # private copy, edited in place
python3 v3/realwork/accept.py --task /tmp/regmap-tasks.jsonl --index N \
  --test v3/jobs/scoping/sawbones-proof/<file>.rs --workdir /tmp/acc-work --reps 3
```

The extractor and the acceptance check worked on the new target with no change to either. The five test files and two limitation files are in `v3/jobs/scoping/sawbones-proof/`. I wrote the tests by hand; no model was involved.

### 5.2 Results

| # | Test file | Mutant (record index) | Expected | Result | Wall time |
| --- | --- | --- | --- | --- | --- |
| 1 | `a1_plus_sign.rs` | `Decimal::parse`, delete the `+` arm (3) | accept | accepted, all checks true | 4.4 s |
| 2 | `a2_negative_scale_floor_ceil.rs` | `Codec::raw_floor_ceil`, `<` to `==` on the denominator sign (18) | accept | accepted | 6.1 s |
| 3 | `a3_text_forms_differ.rs` | `DecimalText::eq` returns true (8) | accept | accepted | 4.9 s |
| 4 | `r1_passes_on_mutant.rs` | same mutant as 3, test only checks a value equals itself | reject | rejected at `d_fails_on_mutant`: "the test also passes on the mutant" | 5.0 s |
| 5 | `r2_fails_on_real_code.rs` | same mutant, test asserts a falsehood | reject | rejected at `c_passes_real` (fails on the real code) | 1.1 s |

All five verdicts match what I expected. The first run of case 1 took 7.6 s (cold build of the test binary); the later figures are warm. Timings within each accepted case: build and first run 0.9 to 2.2 s, repeats 0.6 to 0.8 s, existing suite 1.4 to 1.6 s, mutant build and run 1.0 to 1.4 s.

### 5.3 Two findings that need a fix before a model run

1. **The probe fails inside `const fn`.** `accept.py` puts a `eprintln!` at the entry of the mutated function so it can tell that the test reached it (check g). Printing is not allowed in a `const fn` (compiler error E0015, which I confirmed with a four-line program). So every mutant in a `const fn` is reported as "the mutant did not compile with the test (not a kill)", even for a correct test. Proof: `c1_const_fn_is_signed.rs` and `c2_const_fn_pow10.rs` are correct tests and both were rejected for this reason (4.9 s and 4.8 s). In regmap, 6 of 26 survivors are in `const fn`; the crates have 7 to 33 `const fn` each. A fix: skip the probe for `const fn` and rely on checks c, d and e, or probe with an atomic counter from a non-const wrapper. This was not changed here.
2. **Equivalent mutants.** At least three of the 26 regmap survivors look equivalent by reading (not proven). A model cannot kill them, and the run would count them as failures. They need to be dropped before generation, for example with an exhaustive search over small inputs.

## 6. What I could not determine

- Survivor counts for the other five `no_std` crates (a run takes 4 to 7 minutes per 100 to 300 mutants on this machine; I ran two).
- Seconds per check for the fuzz, wasm and function-task paths: not run (no nightly toolchain, no wasm32 target installed, and no v3 task was written for this study).
- How many `partial` red-team cards are test-only fair: needs a person to read the cards.
- Whether prompts that restate a rule table are short enough for a 2B model in every case: no model was run.
- Whether the 20 specifiable functions are distinct enough from the existing 42 tasks: not compared task by task.

## 7. Thirteen small function tasks for the benchmark suite

Each is one public function, standard library only, 15 to 40 lines, several rules at once. Each can be stated in prose with no project code. "Tests" says what useful skill it checks.

| # | Name | Two-line description | Why it tests something useful |
| --- | --- | --- | --- |
| 1 | `crc16_frame_ok` | Given a byte slice, say whether it is a frame whose last two bytes are the little-endian CRC (poly 0xA001 reflected, start 0xFFFF) of the bytes before them. Frames under 4 bytes are not valid. | Bitwise loops, byte order, and a length guard that is easy to forget. |
| 2 | `format_scaled` | Turn an integer mantissa and a count of decimal places into exact text: keep trailing zeros, a minus sign for negatives, a leading `0.` when the size is below one, no floating point. | Integer arithmetic at edges (i64 minimum, zero places, places above digits). |
| 3 | `parse_plain_decimal` | Parse `[+-]digits[.digits]` into (mantissa, places). Refuse exponents, spaces, empty digits, a second point, more than 38 digits or 38 places. | Many refusal rules at once; a classic place for off-by-one errors. |
| 4 | `assemble_words` | Join 1 to 4 big-endian 16-bit words into one integer with options for word order, byte swap and signedness. A wrong word count gives `None`. | Bit packing and sign extension across widths. |
| 5 | `parse_write_single` | Check an 8-byte request frame: unit 1 to 247, function 6, valid CRC. Return (unit, address, value) or the first failing rule as a static string. | Ordered validation: which error is reported first matters. |
| 6 | `write_rank` | From a setting kind, a class, an energy flag and two trust levels, compute a rank as the largest of several floors, and refuse (None) when untrusted or when the rank would be 4. | Table of interacting floors; checkable by exhaustion. |
| 7 | `lease_state` | Given grant time, now, lifetime and a spent flag, return Valid, Expired, Spent or ClockWentBack. A lifetime of zero is never valid. | State logic with a time that can run backwards and rules that have an order. |
| 8 | `accept_counter` | Decide whether a message counter is fresh: it must be strictly above the last seen one, the jump must not exceed a limit, and a wrap past the maximum is refused. | Replay-protection logic in a few lines; off-by-one on both bounds. |
| 9 | `decode_log_entries` | Read fixed 15-byte big-endian entries (u32, u64, u8 level, u16 code). Drop a trailing partial entry, stop at the first level above 3, return the entries read. | Fixed-width binary parsing with a stop rule and a partial-record rule. |
| 10 | `summarise_series` | From lines `ts,series,value`, skip blanks and `#` lines, reject malformed lines (counted, not fatal), and return per series count, min, max and the list of gaps longer than a limit. | Summariser with a sort order, ranges and a gap rule; a stand-in for log analysis. |
| 11 | `split_topic` | Split a slash-separated topic of 3 to 6 levels into (device, quantity); refuse empty levels, the wildcard characters `+` and `#`, and a topic not ending in `state`. | String splitting with several refusal rules. |
| 12 | `fence_text` | Wrap untrusted text between markers, remove any copy of the markers inside it, cut at a byte budget on a character boundary, and report how many bytes were left out. | UTF-8 boundaries, nested marker removal, a budget; mirrors a real safety rule. |
| 13 | `write_rule_valid` | Given a span of register addresses, a maximum quantity and a list of mapped address ranges, accept only if every address in the span is mapped and the quantity does not exceed the largest mapped run. | Range coverage and interval merging; an everyday check for allow-lists. |

All thirteen have a small, exact reference and plausible wrong versions (wrong bound, wrong order of rules, missing refusal), so they fit the admission test in `v3/taskkit/admit.py`.
