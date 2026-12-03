# The 13 tasks no model solved on the first suite-2 board

Board: run 47036852701 (`results/v3/47036852701/`), suite version 2, six models, 4 samples each, so 24 graded answers per task. None of these 13 tasks got a single pass.

Question for each task: is the task at fault (unclear prose, a rule the prose does not state, a wrong reference, a generator that reaches cases the prose never covers, a signature or harness trap), or is the task fair and the models are not good enough?

## How this was checked

- Read `prompt.md`, `task.json`, the driver and the wrong versions of each task.
- Counted the stage where each of the 24 answers failed, from the grades: `trunc` (the reply hit the output cap inside the code block, so there was no code), `compile` (`cargo check` failed), `public` (failed a prompt example), `hidden` (passed the examples, failed edge or random cases).
- Ran every answer that compiled again, locally, with the task's own runner and judge and the board's seed, to see which rule each hidden failure breaks. No answer failed on a case whose expected output the prose leaves open.
- Read every compile error. All are ordinary Rust slips (indexing a `str` by an integer, comparing `Option` with an integer, `?` on a `Result` in a function that returns `Option`, moved values, made-up methods). None comes from the signature.
- Wrote one solution per task from `prompt.md` and the signature only, without reading `reference.rs` or the driver first, and ran it through the judge: public mode, hidden mode on seeds 1 to 5 (as admission does) and the board's seed. **All 13 passed on the first run.** One exception to "blind": for `add_fractions` the reference was read before the solution was written.
- Rough token sizes below come from the truncated replies themselves: a reply cut at 1,024 tokens holds 3.2 to 4.3 characters per token, depending on the model. The cap for non-thinking models is `n_predict` 1024 (`v3/models.json`); the one thinking model on this board (gpt-oss-20b) gets 3072, reasoning included.

Hidden inputs are not quoted here. Failures are named by the rule they break.

## Summary

| Task | Verdict | Fail stages (of 24) | Main failure |
| --- | --- | --- | --- |
| add_fractions | fair but hard | hidden 14, compile 10 | 7 answers fail one case only: a sum whose two cross products overflow even an i128 |
| batched_bench_row | fair but hard | trunc 16, compile 5, public 2, hidden 1 | verbose replies hit the cap |
| gnu_time_block | **task fault (size)** | trunc 20, compile 3, public 1 | too much code for the 1,024-token cap |
| hex_dump_line | fair but hard | compile 10, public 7, hidden 6, trunc 1 | `from_str_radix` accepts a plus sign; byte slicing on non-ASCII panics |
| interp_table | fair but hard | trunc 11, public 5, hidden 6, compile 2 | rounding of negative halves; overflow in the products |
| kv_line | fair but hard | compile 12, public 6, trunc 4, hidden 2 | borrow and move errors; the prompt's own example fails |
| llama_timing_line | fair but hard (tight) | trunc 13, compile 6, public 5 | the prompt's examples fail; verbose replies hit the cap |
| metrics_record | **task fault (size)** | trunc 20, compile 4 | too much code for the 1,024-token cap |
| parse_cidr | fair but hard | hidden 13, compile 6, public 5 | plus sign accepted; prefix 0 (shift overflow, host bits) |
| parse_cron_field | fair but hard | trunc 11, public 5, compile 4, hidden 4 | the prompt's examples fail; plus sign accepted |
| parse_query | fair but hard | compile 10, hidden 6, public 4, trunc 4 | raw multi-byte characters cast to `u8`; `%` errors |
| rustc_diag_header | fair but hard (tight) | trunc 16, public 4, compile 3, hidden 1 | verbose replies hit the cap; the prompt's example fails |
| time_add | fair but hard | hidden 9, compile 8, public 6, scan 1 | sign accepted; i64 extremes; the negative-offset example fails |

No task file was changed. See "What to decide" at the end.

## add_fractions

Verdict: fair but hard.

- hidden 14, compile 10.
- 7 of the 14 hidden failures (three models) fail exactly one edge case: each answer moves everything to i128 and multiplies straight across. That is enough for every input but one where both cross products are near 2^126, and their sum overflows the i128. The prose warns about exactly this ("Do not let an intermediate product overflow") and names the extreme fraction as an example. Reducing each input first, or adding over the least common denominator, avoids it.
- The rest: checked i64 products that return None where the exact sum fits (5 answers), and unchecked arithmetic or `abs()` on `i64::MIN` that panics (2).
- The compile errors are type slips (comparing i128 with i64, `checked_abs()` compared with an integer, a made-up `gcd` method).
- Own solution: passed on the first run, but it was not blind (the reference was read first).

## batched_bench_row

Verdict: fair but hard.

- trunc 16, compile 5, public 2, hidden 1.
- The reference is 29 lines (about 300 to 400 tokens); a plain solution is about 340 to 450. It fits the cap. The truncated replies are long-winded: a separate parse block per column, comments restating the prose.
- The one hidden failure panics on a one-character line and on a value at the u64 limit. Both are covered by stated rules.
- Own solution: passed on the first run.

## gnu_time_block

Verdict: task fault. The prose is fine; the task needs more code than the reply cap allows.

- trunc 20, compile 3, public 1. Of the 20 answers from the five non-thinking models, 19 hit the cap; the one that ended fails the first prompt example. One reply of the thinking model also ran out of its 3,072 tokens.
- The reference is 58 lines, about 575 to 770 tokens. A plain solution written from the prose is about 3,800 characters, roughly 880 to 1,175 tokens: at or over the cap before any of the extra lines small models write. The authoring brief asks for a reference of about 40 lines and a whole reply within about 1,000 tokens; this task is past both.
- The truncated replies are ordinary, on-track code, not loops.
- Own solution: passed on the first run, so the prose is complete.
- Not changed. Rewording cannot fix this; see "What to decide".

## hex_dump_line

Verdict: fair but hard.

- compile 10, public 7, hidden 6, trunc 1.
- 7 answers fail the prompt's own examples (the mixed-case example and the plain example).
- Hidden failures: `from_str_radix` accepts a leading plus sign (3 answers); byte slicing panics on non-ASCII digits (2); a missing space after the colon is accepted (1). The prose states every one: "A sign such as + or - is not a hexadecimal digit", "Each byte is exactly one space followed by exactly two hexadecimal digits".
- Compile errors: indexing a `str` with an integer (5), `Option` compared with an integer, a two-character char literal.
- Own solution: passed on the first run.

## interp_table

Verdict: fair but hard.

- trunc 11, public 5, hidden 6, compile 2.
- The truncated replies reason in comments about how to round negative halves until the cap ends them. The task itself is small (reference 22 lines).
- Public failures: the prompt's own example where -0.5 must round up to 0 (5 answers).
- Hidden failures: truncating division instead of rounding for negative values (3 answers), overflow panics in `(y1 - y0) * (x - x0)` when the values are near the i64 limits (2), a sign flip (1). The prose states the rounding rule with both signs and warns that intermediates do not fit an i64.
- Own solution: passed on the first run.

## kv_line

Verdict: fair but hard.

- compile 12, public 6, trunc 4, hidden 2.
- Compile errors are mostly ownership: using a moved `String`, `Peekable::as_str` (not a method), `?` on a `Result`.
- Public: the first prompt example fails in all 6, and 2 of them also fail the empty-text example.
- Hidden: a carriage return dropped and tabs not treated as blanks (the prose says the only blanks are space and tab, and a carriage return is ordinary), and escapes inside quotes handled wrong.
- This task already had one prose fix (task version 2), made after the second-reader review. The board ran on version 2.
- Own solution: passed on the first run.

## llama_timing_line

Verdict: fair but hard, with a tight budget.

- trunc 13, compile 6, public 5.
- The reference is 43 lines, about 460 to 610 tokens; a plain solution is about 500 to 660. It fits, but with less room than most tasks. All four replies of one model ended inside the cap, and all four fail the prompt's own examples.
- One wording point checked: "a decimal in hundredths must fit too" also covers the milliseconds per token, whose value is not returned. The reference returns None when it does not fit, which is what the sentence says, and the blind solution read it that way.
- Own solution: passed on the first run.

## metrics_record

Verdict: task fault. The prose is fine; the task needs more code than the reply cap allows.

- trunc 20, compile 4. All 20 answers from the five non-thinking models hit the cap. The four that ended (the thinking model, with its larger cap) do not compile.
- The reference is 67 lines, about 680 to 910 tokens. A plain solution is about 3,100 characters, roughly 725 to 970 tokens. With the usual length of small-model code, a complete reply does not fit in 1,024 tokens. This is past the authoring brief's limits (about 40 lines, about 1,000 tokens for the whole reply).
- Own solution: passed on the first run, so the prose is complete.
- Not changed. Rewording cannot fix this; see "What to decide".

## parse_cidr

Verdict: fair but hard.

- hidden 13, compile 6, public 5.
- Hidden failures, by rule: a plus sign accepted, from `str::parse` (5 answers); prefix 0 panicking on a 32-bit shift (4); prefix 0 not checking the host bits (2); a leading zero in the prefix accepted (2). The prose states each, and spells out "A prefix length of 0 therefore only accepts 0.0.0.0".
- Public: the prompt's first example fails in 5 answers.
- Own solution: passed on the first run.

## parse_cron_field

Verdict: fair but hard.

- trunc 11, public 5, compile 4, hidden 4.
- Public: the prompt's own examples fail (a star with a step rejected, or a list expanded to the whole range).
- Hidden: a plus sign accepted from `str::parse` (3 answers), a panic on a one-value field (1). Both are covered by the prose ("no sign", overflow and range rules).
- The reference is 46 lines, about 300 to 400 tokens; a plain solution is about 380 to 510. It fits; the truncated replies are long.
- Own solution: passed on the first run.

## parse_query

Verdict: fair but hard.

- compile 10, hidden 6, public 4, trunc 4.
- Hidden failures: 4 of 6 walk the text by `char` and push `c as u8`, which corrupts any raw multi-byte character. The prose says "Multi-byte characters can arrive either raw or as several %XY escapes". One accepts an empty key, one a `%` followed by a sign; both are named in the prose.
- Public: one model leaves an incomplete `%` escape in place in all four answers; the prompt shows that exact example giving None.
- Own solution: passed on the first run.

## rustc_diag_header

Verdict: fair but hard, with a tight budget.

- trunc 16, public 4, compile 3, hidden 1.
- The reference is 40 lines, about 450 to 610 tokens; a plain solution is about 580 to 770. It fits, but with little room. One reply finished at 1,003 tokens.
- Public: the prompt's first example fails in 4 answers.
- Hidden: the one answer that passed the examples accepts a location line without its leading spaces or without the space after `-->`. The prose says "one or more spaces, then -->, then one space".
- Own solution: passed on the first run.

## time_add

Verdict: fair but hard.

- hidden 9, compile 8, public 6, scan 1.
- Public: the second prompt example (a negative day offset) fails in 6 answers, all of one model in four.
- Hidden: a leading sign accepted by `str::parse` (5 answers); overflow at the i64 limits, as a panic or a wrong None (4). The prose states each, including "no sign" and "including i64::MIN and i64::MAX".
- Compile errors: `.floor()` on an integer, comparing `str` with `&str`, indexing a `str`.
- Own solution: passed on the first run.

## What to decide

No prose defect was found in any of the 13 tasks, so no task file changed. The catalog, suite hash and task versions are unchanged.

Two tasks, `gnu_time_block` and `metrics_record`, are faulty in a way rewording cannot fix: a correct reply does not fit the 1,024-token cap that most models get. As they stand they mostly measure reply length, not parsing skill. Options:

1. Raise `n_predict` for the suite (for example to 1,536). This changes every model's generation settings, so it needs a new board for comparison.
2. Shrink each task (fewer labels, fewer value forms, fewer cross-field rules) to about 40 lines of reference. That changes what the task measures, so it is a new task version (bump `version` in `task.json`, which also changes the task hash and the suite hash). Rows from older versions are then dropped by the set builder.
3. Leave them in and read their zero as "too big for the cap", not as a parsing result.

`rustc_diag_header` and `llama_timing_line` fit the cap but with little room; any of the three options above would also help them.
