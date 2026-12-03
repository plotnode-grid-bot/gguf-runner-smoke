# v3 record shapes

Two records cross the trust boundary. Validators are plain Python, standard library only.

## Candidate record (`candidate.py`)

Written by a generation job. **Untrusted.** The evaluator treats every field as data.

| Field | Type | Notes |
| --- | --- | --- |
| `model`, `task`, `sample_id` | id string | `[A-Za-z0-9][A-Za-z0-9._-]{0,127}`, no `..`. Used in file paths. |
| `protocol` | string | Name of the prompt protocol. |
| `raw_completion` | string | The model reply as generated. At most 200 kB (UTF-8). |
| `stop_reason` | `stop`, `length`, `error`, `unknown` | `length` means the token limit was hit. `error` means the generation request failed; the grade is `infra`. |
| `wrapped_completion` | string or null | At most 200 kB. Read instead of `raw_completion` only when `protocol` is `v3-body-only-1`. |
| `temperature` | number or null | |
| `seed` | int or null | |
| `prompt_sha256`, `gguf_sha256` | 64 hex or null | |
| `tokens` | `{prompt, generated}` ints or null | |
| `timings` | object of numbers, or null | At most 32 keys. |
| `llama_build`, `cpu`, `run_id` | short string or null | |

Unknown fields are dropped by `validate_candidate`. A field such as `passed` or `status` in a candidate record never reaches the grader. Wrong types are rejected.

## Grade record (`grade.py`)

Written only by the evaluator (`v3/eval`).

| Field | Meaning |
| --- | --- |
| `schema` | `v3-grade-1` |
| `candidate` | `model`, `task`, `sample_id`, `protocol`, `run_id`, `raw_sha256` (sha256 of the raw completion) |
| `task_version`, `task_hash` | `version` from `task.json`, and sha256 over the task directory |
| `evaluator_hash` | sha256 over the sources of `v3/eval`, `v3/schema` and `v3/taskkit` |
| `status` | one value from the list below |
| `detail` | short reason, or null |
| `stages` | list of `{name, ok, ...}` in pipeline order |
| `sources` | `extracted` (after extraction) and `fixed` (after autofix, or null) |
| `rustc_codes`, `diagnostics` | error codes and a repair-safe diagnostics text |
| `extracted_from` | `raw_completion` or `wrapped_completion` |
| `seed`, `cases`, `timing` | hidden-run seed and case count, stage wall times |
| `behaviour_hash` | sha256 of the runner's hidden-mode outputs file, or null when the hidden run did not happen. Equal hashes for one task and one seed mean equal behaviour on every hidden case. For offline study only: never shown to a model. |
| `scan_bypassed` | only present in containment tests; never with `pass` |

## Status

| Status | Meaning |
| --- | --- |
| `pass` | The judge found every public and hidden case answered correctly, and the runner exited cleanly. |
| `wrong_answer` | It built and ran, but the judge found a case that differed from the reference or had no output (a crash or a limit kill). |
| `compile_error` | The candidate crate did not compile on its own, even after one compiler autofix. |
| `signature_mismatch` | The candidate compiled alone, but the runner could not call the entry function. |
| `banned_construct` | The source scan found a construct that could read files or env, or escape the rules. |
| `extraction_failed` | No Rust source defining the entry function was found in the reply. |
| `truncated` | The reply hit the token limit inside an unclosed code block. |
| `timeout` | The runner hit its per-case limit or its wall clock limit, or a build hit its wall clock limit. |
| `infra` | Trusted code or the machine failed: bad record, judge build or run failed, docker error. Never caused by candidate code. |

`infra` makes a model incomplete, not failed. See `v3/eval/complete.py`.

## Mutant grade record (`mutant_grade.py`)

Written only by `v3/realwork/evaluate_mutant.py`. Same shape as the grade record, with schema `v3-mutant-grade-2`, a `task` block (id, package, file, line, function, mutant) instead of `seed` and `cases`, `target_commit`, `test_name`, `probe`, `reach`, `suite_failed`, and its own statuses and stages (validate, extract, scan, place, build_original, list, run_original, build_mutant, run_mutant, build_probe, run_probe, suite). `reach` says how the evaluator proved that the test went through the mutated function, with the same method and values as `v3/realwork/accept.py`: `probe` (a probe in the exact mutant build), `const_fn_demoted_probe` (the mutant is in a `const fn`: a second build of the same mutant with that fn's `const` blanked carries the probe; stages `build_probe` and `run_probe`), or null. An `accepted` grade needs a reach method, every stage of that method passed, a target commit, and no scan bypass. `not_checkable` (the probe build of a const fn mutant does not compile, because a const context needs the fn) has a null reach and is never accepted. Version 2 adds `reach`, the two probe stages and `not_checkable`; version 1 accepted a const fn mutant without any reach proof. The statuses are listed in `mutant_grade.py` and in `v3/realwork/README.md`.
