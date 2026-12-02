Write parse_cron_field.

It takes one cron-style field and the allowed range min to max (both inclusive), and returns Option<Vec<u32>>: the sorted list of the values the field matches, each value once. It returns None when the field breaks a rule below. You can rely on min <= max and on max - min being at most 1000, but min and max can be as large as u32::MAX.

A field is one or more items separated by commas. Each item is a base, optionally followed by a slash and a step.

- The base is one of: a star '*' (every value from min to max), a number N, or a range N-M.
- A number is one or more ASCII digits (leading zeros are fine, no sign) and must fit in a u32.
- Every number of the base (N, and also M in a range) must lie from min to max inclusive. The step is not compared with min and max. In a range N must not be greater than M ("5-5" is fine, "6-5" is not).
- The step is a number that must be at least 1 (so 0 is invalid). It can be larger than the whole range.
- With a step, the item matches the values lo, lo+step, lo+2*step, and so on, as long as the value is not greater than hi. For a star, lo is min and hi is max. For a range N-M, lo is N and hi is M. For a single number N with a step ("5/10"), lo is N and hi is max. Without a step, a star matches every value from min to max, a range matches every value from N to M, and a single number matches just itself.
- Values must not overflow: stepping near u32::MAX must not wrap around or panic.
- The result is the union of all items, sorted, without duplicates.
- Anything else is invalid, and so is an empty field, an empty item (such as a trailing comma), a missing number ("-5", "5-", "*/", "/5"), a second slash or dash, a star inside a range, a space, or any other character.

Example: with min 0 and max 59, "*/20" gives Some([0, 20, 40]) and "5,1-3,2" gives Some([1, 2, 3, 5]).

Example: with min 1 and max 31, "*/10" gives Some([1, 11, 21, 31]) and "0-5" gives None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
