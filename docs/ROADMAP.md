# Roadmap

Status as of 2026-12-03. This page has the phases with their proof, the planned work, and what is not planned. Anything under "planned" is a plan, not code on `main`. Details for planned items are left out on purpose until they exist.

The system's purpose is "propose, then prove". Every item below keeps that: a model proposes, a deterministic filter decides. No claim that one model or method beats another counts without the number of cases, an interval and a paired test.

## Phases

"Proof" says what shows a phase is done. **repo** means you can check it in this repo. **notes** means it comes from planning notes and the run log is not in the repo.

| Phase | What | Status as of 2026-12-03 | Proof |
| --- | --- | --- | --- |
| 0. Harden the baseline | Old workflows: no stored token, pinned actions, image, llama.cpp build and model files. Unit tests on every push. Search frozen. Machine failures marked as such. Ranking fails closed. Boards labelled "smoke only" | Done | repo: actions pinned by hash and `persist-credentials: false` in every active workflow (the parked split workflow is left as it was), `pins.json`, `ci.yml` runs on every push, the freeze check in `gguf-search.yml`, the README banner. notes: hardened arena and harness runs passed on real runners |
| 1. Trust boundary | The evaluator: extract, scan, compile with no network, compiler autofix, sandboxed run, grade records only it can write, completeness check. Runner and judge are separate programs | Done | repo: `v3/eval/`, hostile test answers under `v3/eval/testdata/hostile/` (14 hostile files and one good one), 12 containment tests in `v3/eval/tests/test_containment_docker.py`, workflow `v3-selftest.yml`. notes: all of them ended contained with the right status on a real runner, and the stored answers re-graded through it |
| 2. Suites | Task kit and admission test. 42 tasks. A real-work track beside it | Done. Suite version 1 (42 tasks) and version 2 (83 tasks, three families) admitted in CI. The mutant-killer job has run twice on the target project | repo: 42 tasks in `v3/tasks/catalog.json`, each with 8 to 14 wrong versions, `v3-admit.yml`. The real-work survey and 10 accepted and 4 rejected hand-written tests in `v3/realwork/README.md`. notes: all 42 passed admission in CI, and a second reader solved all 42 from the prose, with one sentence fixed |
| 3. Engine | Lab runs, then the new generator: one server per job, several samples, stop at the closing fence, larger cap, stop reason recorded, exact signature in the prompt | Measured. The new generator is live | repo: 18 lab run directories in `results/lab/`, the memory question answered ([FINDINGS.md](FINDINGS.md) section 1), a yes for 12B and 14B models (section 2), `v3/gen/`. notes: first end-to-end run 46949047818. Not yet in the repo: a before-and-after number for tokens per runner-hour with ranges, which needs a published board |
| 4. Factory | Generate, evaluate and publish as three jobs. Head-to-head experiments. Race the pool. Choose the roster by what each model adds | In progress. Generate, evaluate and publish jobs; generation split across runners (shards); rounds, the attempt log and the set builder are live. Boards: 15 models on suite 1, 6 models on suite 2. First per-family sets built (low confidence). Next: second run per model for stability, a wider roster on suite 2, and round experiments | repo: `v3-run.yml`, `v3-set-run.yml`, `v3-round.yml`, `v3/rounds/`, `v3/configs/`, `v3/sets/`. Done when: the board shows tasks solved per runner-hour with intervals on both suites (puzzles and real work) |
| 5. Bigger brains | The largest model that fits one runner, cheap-first escalation, a Rust add-on trained from filter-accepted answers | Not started as such. The big-model load tests are done | repo: 10 large models loaded on one runner (FINDINGS section 2). Done when: each item has a measured number beside the baseline |
| 6. Move and plug in | Move the system to the account that tests the target project, and start mutant killers there for real | Not started. Waiting on a decision | Done when: the move is made and the first mutant-killer run happens there |

Phases 0 to 3 are done. Phase 4 is in progress. The phase 2 and phase 3 proof that is "notes" only should be replaced by links to run ids once those runs are in `results/`.

## Planned work

Items marked "(built)" are on `main` and are waiting for their first real run. Their design is in `v3/README.md` and `v3/realwork/README.md`. The other items are plans.

| Item | Why | How we will know it is done |
| --- | --- | --- |
| **Rounds** (built) | One mechanism for repair, escalation and hard tasks. Round 1 runs every task with the cheapest good configuration and several samples. The evaluator grades. Round 2 takes only the unsolved tasks and moves to the next configuration (a repair turn, a bigger model, or thinking on), until solved or out of budget. It keeps the trust boundary: generation never runs model code, and each round is generate, then evaluate | A multi-round run publishes a board where later rounds only touched unsolved tasks, and per-round counts add up |
| **The attempt log** (built) | Every attempt becomes one row: this configuration, this kind of task, accepted or not, this many tokens. Everything else (sets, rankings, "what each model adds") is rebuilt from the log | A published log from which a board can be rebuilt with no other input |
| **Configurations and per-task-type sets of up to eight** (built) | A configuration is model, quantisation, prompt protocol, sampler settings, and thinking on or off. A set is up to eight configurations, cheapest first. The run walks down the set until an answer is accepted. Build it by adding the configuration that solves the most not-yet-solved tasks per runner-second. Stop at eight, or when the next one adds nothing distinguishable from zero. Choose on two task families and check on a third. Keep a frozen test set nobody tunes on. Send one attempt in ten to a configuration outside the set so new models get a fair trial | A set chosen on two families solves more of the third family per runner-hour than the best single configuration, with an interval and a paired test |
| **The mutant-killer job** (built) | The real job: read an existing function and write a test that kills a surviving mutant. A different skill from writing a small function from prose. The survey found 181 fair candidates in three crates, and a check that takes about 2.3 s per proposed test ([FINDINGS.md](FINDINGS.md) section 10) | A workflow that runs a model over the survivor list, checks each proposed test in the sandbox with `v3/realwork/accept.py`, and publishes accepted tests per runner-hour with an interval |
| **Grow the task suite to about 120** | With 42 tasks a pass rate is known to about plus or minus 15 points. Suite version 2 has 83 (text 32, numeric 22, state 29). About 40 per family gives tighter intervals, and set building needs more tasks | The catalog lists about 120 tasks, all admitted in CI, all second-read |
| **Further job types** | Each has a cheap mechanical filter. See the next section | Per job type: one proven example through the filter, then a model run with a published rate |
| **Head-to-head experiments** | Each arm is one extra configuration, so the board decides. See the list below | One published board per comparison, with intervals and a paired test, at equal tokens where the arm is about thinking |
| **Model shortlist to test** | Which models under about 13 GiB give the most accepted answers per runner-hour, and which fail in different ways. See the list below | The first full board runs the eight baseline models on all 42 tasks. The second adds the large models on arm64 |
| **A Rust fine-tune from filter-accepted answers** | The filters give free, exact labels. Answers they accept can train a Rust add-on. **The labels are not free of error, only free of cost:** a model trained on this filter's output learns the filter's blind spots, and the board cannot see that, because the board uses the same filter. The held-out split does not help: it is graded by the same judge. Only a second independent check, or a person reading accepted answers, can catch it | A measured number beside the baseline: the tuned model against the same base on tasks not used for training, **and** a hand audit of a sample of accepted answers from the training corpus, done before the first tuned model is reported as better |
| **Move the system to the account that tests the target project** | The planned home is the account whose job is testing that project | The workflows run on that account with the same pins, and a first run there gives the same grades as a run here on the same inputs |

### Head-to-head experiments

| Comparison | Question |
| --- | --- |
| Whole function against body only | Does showing the exact signature and asking for the whole function beat asking for the body? `v3-whole-fn-1` against `v3-body-only-1`, both already in `v3-run.yml` |
| Thinking on against off, at equal tokens | Does thinking beat several tries without it, token for token, when a checker exists? Planned idea: draft twice without thinking, spend thinking tokens only where the drafts disagree |
| Vendor sampling settings against a flat setting | Each vendor publishes its own temperature and top_p (the registry already holds them). Does the vendor value beat a flat 0.7? |
| A rule-checklist prompt | The model first restates each rule as a one-line comment, then writes the code. Aimed at "nearly right, missed one rule" |
| Planner plus coder | One model writes a short plan, another writes the code several times |
| Several answers per prompt evaluation | One prompt evaluation, several completions. `n_cmpl` in `v3-run.yml` is the first step and is off by default. Does it give more answers per runner-hour at the same quality? |
| Quantisation levels | The big models that fit are heavily compressed (Q2 and Q3). Same model at several levels: what does it cost in accepted answers? |

### Model shortlist to test

Status as of 2026-12-02: in the registry, loaded in the lab, and not yet on a published board.

| Group | Models |
| --- | --- |
| Baseline models, first full board | The eight in `models.json`: `deepseek-coder-6.7b`, `qwen35-4b`, `gemma4-e2b`, `qwen3-8b`, `gemma4-e4b`, `granite-4-2-8b`, `ornith-1-5-9b`, `qwen35-9b` |
| Large models, second board, on arm64 | `gemma4-12b`, `gpt-oss-20b`, `lfm25-24b-a2b`, `qwen3-coder-reap-25b-a3b`, `qwen36-35b-a3b`, `qwen3-coder-30b-a3b`, `gemma4-26b-a4b`, `gemma4-26b-a4b-iq3` |
| Loaded in the lab, not in the registry | Qwen2.5-Coder 14B, Strand-Rust-Coder 14B |

### Further job types

**Order of work.** Set by the owner on 2026-12-02.

1. **Our own tests first.** Phase 4: the first full board on the 42-task suite, the first set-run and the first sets. Until these numbers are trusted, nothing we report to another project is trusted either.
2. **Then the target project (FlynnOS).** Mutant killers on its public code, and the QUORRA contrarian formaliser (`v3/jobs/quorra/`, built, one run on corpus E6, experimental and advisory).
3. **Then other projects.** Work scoped for other public repos (the studies under `v3/jobs/scoping/`) comes only after 1 and 2. Its purpose is to make the models better at more kinds of task. Those projects are not waiting on it.

**Waiting, in this order**

| Item | State | Waits for |
| --- | --- | --- |
| Task suite version 2: 83 tasks, including six log and record parsing tasks | Written, second-read and admitted (83 of 83) on a branch | The 42-task baseline board, so that the first boards share one suite |
| QUORRA formaliser, further runs and a recommendation | Built. One bounded run on corpus E6 | Step 1 |
| Coverage seed and property-test jobs on the target project | Scoped on a branch | Step 1, and a fix on the target side for one finding |
| Jobs for other projects | Paper studies only | Steps 1 and 2 |
| Tuning a small model on things the gate has caught | Not started. A question for later | Not planned |

Grouping as of 2026-12-02. "Mechanical filter" is the check that decides. A model's claim never counts without it.

**Being built**

| Job | Mechanical filter |
| --- | --- |
| Kill a surviving mutant with one test | The test compiles, passes on the real code five times, the crate's existing suite still passes, it fails on the mutant, and the failure went through the mutated function |

**Next** (the filter is cheap with what exists)

| Job | Mechanical filter |
| --- | --- |
| Property-test generator that holds on the real code and fails on a mutant | Same acceptance check as above, with seeded generators and repeated runs |
| Doc example that compiles and runs | The example compiles and passes on the real code, and fails on a mutant |
| Fuzz seeds and dictionaries, kept only when they add coverage | Measured coverage before and after. No gain, no keep |
| Fuzz harness drafts | The harness compiles, runs a fixed time without crashing on known-good input, and reaches the target function |
| A second implementation of a function, for differential checking | The task kit's runner and judge already compare two programs on thousands of inputs. A second implementation is kept only if it agrees with the first where both are right and disagrees where one is wrong |

**Needs something that does not exist yet**

| Job | Mechanical filter | What is missing |
| --- | --- | --- |
| Disguised planted identifiers that a privacy scanner must still catch | The scanner flags the planted item. A disguise it misses is a finding | A scanner callable inside the sandbox |
| Odd but valid workflow files that a workflow lint must still flag | The lint flags the file, and the file still parses as a valid workflow | A workflow lint in the sandbox |
| Adversarial variants of known-bad patches that a merge gate must still catch | The merge gate still rejects the variant, and the variant is still bad (it fails the original failing test) | A merge gate and a set of known-bad patches |
| Synthetic test data that is schema-valid and scanner-clean | Validates against the schema, and the scanner reports nothing | A schema validator and the scanner |
| Proof helper search, checked by a verifier | The verifier accepts the proof | A verifier and a proof target |
| Small performance patches, checked by the full CI | The full CI passes, and a benchmark shows a gain | Access to the full CI and a stable benchmark |

**Advisory only**

| Job | Rule |
| --- | --- |
| Readers: failure labels, description-against-diff claims, dependency diff notes | Every claim a reader makes is confirmed mechanically (a rerun, a diff check, a lookup). An unconfirmed claim is dropped. A reader never gates anything on its own |

## Not planned, and why

| Idea | Why not |
| --- | --- |
| Splitting one model across several runners | Everything up to a 12.0 GiB file loads on one runner. The one split measurement, a 14B model on two runners, generated at 2.2 tok/s against 3.40 on one runner (`results/split/latest`, [FINDINGS.md](FINDINGS.md) section 2). The track is parked and its files must not be changed |
| Small models as judges | The evaluator is the only judge. Model output is never trusted to decide a grade. The notes also report that picking by vote among models is a trap, while picking by measured coverage captures nearly all of the possible gain. That is outside research and was not re-run |
| Draft-model speedups on CPU | The notes report that a draft model does not pay on a 4-core CPU for this kind of model, and one measured case halved the speed. That is outside research, not re-run here. Skipped |
| Code that rewrites model output headers | The prompt shows the exact signature, the model returns the whole function, and the signature is checked by compiling against a stub. Nothing rewrites the model's code |
| A grammar that bans comments | Cut in the final plan. The notes record no further reason |
| Models under 2B in the pool | Cut in the final plan. The notes record no further reason |
| Feeding a model "you disagree" without a check | In a factory with no reference, a disagreement cannot say which side is wrong, and telling a model it disagrees can push a correct answer to a wrong one. Disagreement is only used with a deterministic check behind it: finding weak tests, trap cards after the reference confirms the bug, and a separately labelled repair protocol |
| `proptest` and `miri` in the sandbox | The sandbox has no network, so the checker uses its own seeded generator with no outside crates. `miri` has nothing to do while `unsafe` is banned. Shrinking failing inputs is a good idea and may come later |
