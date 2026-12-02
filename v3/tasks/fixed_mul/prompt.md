Write fixed_mul.

It multiplies two signed fixed-point numbers. A fixed-point number with frac fractional bits is stored in an i64 called its raw value, and the number it stands for is raw / 2^frac. So with frac 2, the raw value 6 stands for 1.5.

fixed_mul takes the raw values a and b (both i64) and the frac (u32), and returns Option<i64>: the raw value of the product, with the same frac. In raw terms the exact answer is a * b / 2^frac, which is usually not a whole number.

- If frac is greater than 31 the result is None. A frac of 0 is allowed, and then the exact answer is just a * b.
- The exact value a * b is not limited to 64 bits, and it must not be cut down before it is divided. The answer is based on the exact mathematical value.
- Round the exact answer to the nearest whole number. When it is exactly halfway between two whole numbers, round to the even one (so 2.5 gives 2, 3.5 gives 4, -2.5 gives -2, -1.5 gives -2, 0.5 gives 0, -0.5 gives 0).
- If the rounded answer does not fit in an i64 the result is None. The check is done on the rounded answer, so a value that rounds up just past i64::MAX is None.

Example: a 3, b 1, frac 1 gives Some(2), because 3 * 1 / 2 = 1.5 rounds to the even number 2. A 5, b 1, frac 1 gives Some(2), because 2.5 rounds to 2.

Example: a -3, b 1, frac 1 gives Some(-2). A 6, b 6, frac 2 gives Some(9), because 1.5 times 1.5 is 2.25, which is 9 / 4.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
