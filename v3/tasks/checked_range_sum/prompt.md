Write checked_range_sum.

It takes three i64 values: start, end and step. It returns Option<i64>: the sum of the arithmetic sequence that begins at start and moves by step each time, and stops before it would pass end. The end value itself is included when the sequence lands on it exactly.

The terms are start, start + step, start + 2*step, and so on. The direction follows the sign of step:
- When step is positive the sequence goes up. A term is kept while it is less than or equal to end.
- When step is negative the sequence goes down. A term is kept while it is greater than or equal to end.

If the very first term (start) is already past end for that direction, there are no terms and the sum is Some(0). For example, a positive step with start greater than end is an empty sum, not an error, and not a range that is walked backwards.

A step of 0 gives None, always, even when the range would be empty.

The result is None when the exact sum does not fit in an i64. The terms themselves always lie between start and end, so they cannot overflow. The inputs can describe billions of terms or more (even more than 2^63), so the answer must come from a formula and not from adding the terms one at a time. A sum that is large in the middle of the calculation but fits at the end is a valid answer.

Example: start 1, end 10, step 3 has the terms 1, 4, 7, 10 and gives Some(22).

Example: start 5, end 1, step 1 has no terms and gives Some(0). Start 10, end 1, step -3 gives Some(22).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
