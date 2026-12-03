Write mod_pow_checked.

It takes three u64 values: base, exp and m. It returns Option<u64>: the remainder of base raised to the power exp, divided by m.

The special cases, in this order:
1. If m is 0, the result is None (there is no remainder modulo 0).
2. If m is 1, the result is Some(0). Every whole number leaves remainder 0 when divided by 1, and that includes base^0.
3. If exp is 0 (and m is at least 2), the result is Some(1). This holds for every base, including a base of 0, so 0^0 counts as 1.

In every other case the result is Some(r) where r is the remainder of base^exp divided by m, a number from 0 to m - 1. Use the exact mathematical value of base^exp. The base can be larger than m, and base, exp and m can each be as large as u64::MAX. The power itself is astronomically large, so it cannot be computed directly and exp cannot be counted down one by one: the work must stay small even for an exp near 2^64. No step may overflow, even when m is close to u64::MAX.

Example: base 2, exp 10, m 1000 gives Some(24), because 2^10 = 1024.

Example: base 7, exp 0, m 5 gives Some(1). Base 7, exp 0, m 1 gives Some(0). Base 5, exp 3, m 0 gives None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
