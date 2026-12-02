Write apply_ledger.

It takes a starting u64 and a text ledger, and returns Option of the final u64.

Split the text on newline characters. Trim spaces, tabs, and carriage returns from both ends of each line. Skip a line that is empty after trimming. Every other line has exactly three fields, separated by one or more spaces or tabs: a base, the word add, and an amount.

A base or an amount is a decimal integer that fits in a u64. No sign is allowed, not even a plus sign. No leading zero is allowed. The only zero is the single character 0. The word must be exactly add, in lowercase. Any other word, a missing field, any extra field, or any bad integer makes the line malformed.

current starts at the given start. Process the kept lines in order. A well-formed line applies only when its base equals current. Applying it sets current to current plus the amount. An amount of 0 is allowed. If that addition would overflow a u64, the line does not apply. A sum of exactly 18446744073709551615 does not overflow.

If any line is malformed or does not apply, return None. Do not skip it and go on. If every kept line applies, return the final current. Text that is empty, or only blank lines, returns the start.

Example: start 0 and the line "0 add 2" returns 2.

Example: start 7 and the two lines "7 add 3" and "7 add 1" return None, because the second base is stale (current is 10 by then).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
