Write saturating_stats.

It takes a slice of i32 values and returns Option<(i32, i32, i64, i32, usize)>: five numbers (min, max, sum, mean, at_or_above) describing the slice.

- If the slice is empty the result is None.
- min is the smallest value and max is the largest value.
- sum is the exact sum of all the values, as an i64. It is never clamped, cut down or wrapped: the values are i32, so the sum of any slice that can be passed fits in an i64.
- mean is the exact average sum / count rounded down toward negative infinity (the floor). So the mean of 1, 2 and 4 is 2 (2.33 rounds down) and the mean of -1 and -2 is -2 (-1.5 rounds down to -2, not up to -1). The mean always fits an i32.
- at_or_above is a usize: how many values in the slice are greater than or equal to the rounded mean (the whole number found in the previous rule, not the exact average). A value equal to the rounded mean counts, even when the exact average is a little higher.

Example: the slice [1, 2, 4] gives Some((1, 4, 7, 2, 2)). The mean is 2, and the values 2 and 4 are at or above it.

Example: the slice [-1, -2] gives Some((-2, -1, -3, -2, 2)). The mean is -2, and both values are at or above it. The slice [i32::MAX, i32::MAX] has the sum 4294967294.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
