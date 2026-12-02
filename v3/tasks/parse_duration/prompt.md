Write parse_duration.

It takes a duration string and returns Option of the total number of seconds as a u64.

A duration string is one or more parts written one after another with nothing between them. A part is a number followed by one unit letter. The units are h for hours (3600 seconds each), m for minutes (60 seconds each) and s for seconds (1 second each). The letters are lowercase only.

The rules:

- The parts must appear in the order h, then m, then s. Each unit may appear at most once. Any part may be left out, but there must be at least one part. So "2h7s" is fine, and "7s2h", "3m4m" and the empty string are not.
- A number is a run of ASCII digits. It has no sign. It may not start with 0 unless it is exactly the single digit 0, so "0s" and "20m" are fine and "07s" is not. The runs can be very long, so do not trust a parse to succeed.
- A number is not limited to 59. "90m" is fine and means 5400 seconds.
- Every character of the string must belong to a part. Spaces, a trailing number with no unit, a unit with no number, and any other character make the result None.
- The total is the sum over the parts of number times seconds per unit. If any product or the sum does not fit in a u64, return None. A total of exactly 18446744073709551615 is fine.

Example: "1h30m5s" returns Some(5405).

Example: "90m" returns Some(5400). "1m1h" returns None because the order is wrong.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
