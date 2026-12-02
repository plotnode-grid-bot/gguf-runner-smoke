Write metrics_record.

It checks one record of a metrics file. The record was one JSON object; it has already been split for you into (key, value) pairs, in the order they appeared. Each value is the raw JSON text of that value, for example 19.26, null, true or "gemma4-e2b" (with the double quotes). You do not need a JSON parser: every check below is a plain text check on the value.

Return Ok(()) when the record is valid. Otherwise return Err with a short code, as described below. When several things are wrong, the first one found in the order below is the one reported.

Step 1. Go through the pairs in order. For each pair, check these three things in this order and stop at the first failure:
- The key must be known. The known keys are the twelve required keys elapsed_sec, error, eval_tokens, gen_tps, id, passed, prompt_tokens, prompt_tps, rss_kib, task, tests_passed and tests_run, plus the optional key repaired, plus any key that starts with attempt0_. Otherwise return Err("unknown:" followed by the key).
- The key must not have appeared in an earlier pair. Otherwise return Err("duplicate:" followed by the key).
- The value must have the right form for its key (table below). Otherwise return Err("value:" followed by the key).

Value forms. A whole number is one or more ASCII digits with no sign, no leading zero (only 0 itself may start with 0), and a value that fits in a u64. A decimal is a whole part (one or more ASCII digits, no leading zero, any size), optionally followed by a dot and one or more ASCII digits. No sign, no exponent, no spaces anywhere.
- id and task: a double quote, then one or more characters, then a double quote. The characters between the quotes may only be lowercase ASCII letters, ASCII digits, hyphen, underscore and dot, and the first of them must be a lowercase letter or a digit.
- passed: true or false. repaired: true, false or null.
- error: null, "compile" or "no-code" (the last two with their double quotes).
- elapsed_sec: a decimal. gen_tps and prompt_tps: a decimal or null.
- rss_kib, tests_run and tests_passed: a whole number. eval_tokens and prompt_tokens: a whole number or null.
- A key that starts with attempt0_: any value at all.

Step 2. Each of the twelve required keys must be present. Check them in the order listed above (elapsed_sec first, tests_run last) and return Err("missing:" followed by the first missing key).

Step 3. Rules across fields, checked in this order:
1. tests_passed must not be greater than tests_run. Otherwise Err("rule:tests").
2. If error is not null, tests_run must be 0. Otherwise Err("rule:error_tests").
3. passed must be true exactly when error is null, tests_run is greater than 0 and tests_passed equals tests_run. If passed is true without all three, or false with all three, return Err("rule:passed").
4. prompt_tokens and eval_tokens must be both null or both not null. Otherwise Err("rule:tokens").

Example: the pairs elapsed_sec 12.5, error null, eval_tokens null, gen_tps 9.1, id "model-a", passed true, prompt_tokens null, prompt_tps 80.0, rss_kib 4000000, task "task_b", tests_passed 6, tests_run 6 give Ok(()).

Example: the same pairs with tests_passed 5 give Err("rule:passed"). With gen_tps +9.1 instead they give Err("value:gen_tps").

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
