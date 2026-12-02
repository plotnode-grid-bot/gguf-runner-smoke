Write round_to_multiple.

It takes an i64 value x and an i64 step, and returns Option<i64>: the multiple of step that is nearest to x.

The multiples of step are all the numbers k * step for a whole number k (k can be negative or zero, so 0 is always a multiple). The nearest one is the multiple with the smallest distance to x.

- If x is exactly halfway between two multiples, pick the one that is farther from zero. So with a step of 10, 15 gives 20 and -15 gives -20.
- If x is already a multiple of step, the result is x.
- If step is 0 or negative, the result is None.
- If the chosen multiple does not fit in an i64, the result is None. This can happen at both ends: for example, i64::MAX with a step of 10 rounds to a multiple that is above i64::MAX. Rounding is decided first on the exact mathematical values, and only then is the fit checked.

x and step can be anywhere in the full i64 range, so take care that no step of the calculation overflows even when the final answer fits.

Example: x 7, step 3 gives Some(6). X 8, step 3 gives Some(9).

Example: x 7, step 2 gives Some(8), and x -7, step 2 gives Some(-8), because both are exact ties.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
