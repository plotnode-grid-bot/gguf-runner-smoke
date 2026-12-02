# v3 record shapes

Two records cross the trust boundary. Validators are plain Python, standard library only.

## Candidate record (`candidate.py`)

Written by a generation job. **Untrusted.** The evaluator treats every field as data.

| Field | Type | Notes |
| --- | --- | --- |
| `model`, `task`, `sample_id` | id string | `[A-Za-z0-9][A-Za-z0-9._-]{0,127}`, no `..`. Used in file paths. |
| `protocol` | string | Name of the prompt protocol. |
| `raw_completion` | string | The model reply as generated. At most 200 kB (UTF-8). |
| `stop_reason` | `stop`, `length`, `error`, `unknown` | `length` means the token limit was hit. |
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
| `seed`, `cases`, `timing` | hidden-run seed and case count, stage wall times |
| `scan_bypassed` | only present in containment tests; never with `pass` |

## Status

| Status | Meaning |
| --- | --- |
| `pass` | Public and hidden checker runs finished every case with no mismatch. |
| `wrong_answer` | It built and ran, but a case differed from the reference, or it hit the memory limit. |
| `compile_error` | The candidate crate did not compile on its own, even after one compiler autofix. |
| `signature_mismatch` | The candidate compiled alone, but the checker could not call the entry function. |
| `banned_construct` | The source scan found a construct that could read files or env, or escape the rules. |
| `extraction_failed` | No Rust source defining the entry function was found in the reply. |
| `truncated` | The reply hit the token limit inside an unclosed code block. |
| `timeout` | A build or run hit its wall clock limit, or the checker hit its per-case limit. |
| `infra` | The evaluator could not reach a verdict: bad record, tool failure, unreadable checker output. |

`infra` makes a model incomplete, not failed. See `v3/eval/complete.py`.
