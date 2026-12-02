Write scale_round.

It takes three u64 values: value, num and den. It returns Option<u64>: the number value * num / den, rounded to a whole number.

Work with the exact mathematical value of value * num / den. The product value * num can be larger than a u64, and that is not an error by itself. Round to the nearest whole number. When the exact value is exactly halfway between two whole numbers, round to the even one (so 2.5 gives 2, 3.5 gives 4, 0.5 gives 0 and 1.5 gives 2). Any value that is not exactly halfway goes to the nearest whole number as usual.

The result is None when den is 0. The result is also None when the rounded answer is more than u64::MAX. The rounding is done first, so an exact value just below 2^64 that rounds up to 2^64 is None.

When num or value is 0 the result is Some(0) (if den is not 0).

Example: value 5, num 1, den 2 gives Some(2). Value 7, num 1, den 2 gives Some(4).

Example: value 10, num 1, den 3 gives Some(3), because 3.33 is nearest to 3.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
