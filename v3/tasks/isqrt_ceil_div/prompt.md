Write isqrt_ceil_div.

It takes two u64 values, n and d, and returns Option<(u64, u64)>: a pair (s, c) of whole numbers.

If d is 0 the result is None, whatever n is. Otherwise the result is Some((s, c)) with these two parts:

- s is the floor of the square root of n: the largest whole number s with s * s <= n.
- c is a ceiling of a quotient. The ceiling of a / d is the smallest whole number that is not less than the exact value a / d (so the ceiling of 0 / d is 0, and the ceiling of 10 / 5 is 2, not 3). Normally c is the ceiling of n / d. But when n is a perfect square (s * s == n, which includes 0 and 1), c is the ceiling of s / d instead.

n can be as large as u64::MAX, and d can be too. The answer is always exact: do not use floating point numbers, and no step may overflow.

Example: n 17, d 5 gives Some((4, 4)). The root is 4, 17 is not a perfect square, and 17 / 5 = 3.4 has the ceiling 4.

Example: n 16, d 5 gives Some((4, 1)). The number 16 is a perfect square, so c is the ceiling of 4 / 5, which is 1.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
