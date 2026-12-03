Write batched_bench_row.

It reads one data row of the markdown table that llama-batched-bench prints, and returns Option of a vector of ten u64 values, or None when the line is not a valid data row.

The table has ten columns, in this order: PP (prompt tokens), TG (generated tokens), B (parallel sequences), N_KV (cache size), T_PP (prompt seconds), S_PP (prompt speed), T_TG (generation seconds), S_TG (generation speed), T (total seconds), S (total speed).

Row shape:

- The line must start with the character | and end with the character |. Nothing may come before the first | or after the last one, not even a space or a carriage return.
- Between them, the line is split at every | into cells. There must be exactly ten cells.
- In each cell, remove spaces (U+0020 only) from both ends. What is left is the cell value. It must not be empty. Tabs are not removed, so a tab makes the value invalid.

Cell values:

- PP, TG, B and N_KV are whole numbers: one or more ASCII digits.
- T_PP, T_TG and T are decimals with exactly three digits after the dot, such as 12.166. They are returned in thousandths (milliseconds), so 12.166 gives 12166.
- S_PP, S_TG and S are decimals with exactly two digits after the dot, such as 44.46. They are returned in hundredths, so 44.46 gives 4446.
- A decimal is one or more ASCII digits, a dot, and the exact number of digits named above. No number may have a sign or a leading zero: the digits before the dot, and the digits of a whole number, may start with 0 only when they are exactly the single digit 0. So 0.004 is fine and 00.004 is not.
- Every returned value must fit in a u64.

Checks across cells, done after every cell is read:

- B must be at least 1.
- N_KV must equal (PP + TG) times B.
- T must be within 1 of T_PP + T_TG, all counted in thousandths. So with T_PP 0.004 and T_TG 0.010, a T of 0.013, 0.014 or 0.015 is fine, and 0.016 is not.
- If (PP + TG) times B, or T_PP + T_TG, does not fit in a u64, return None.

The header row and the dashed row below it are not data rows; they give None like any other invalid line.

Return Some(vector) with the ten values in column order.

Example: "|   256 |     64 |    2 |    640 |    5.120 |   100.00 |   20.481 |     6.25 |   25.600 |    25.00 |" returns Some(vec![256, 64, 2, 640, 5120, 10000, 20481, 625, 25600, 2500]).

Example: the same line with 641 in place of 640 returns None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
