Write digit_sum_base.

It takes a u64 value n and a base (u32), and returns Option<(u32, u32)>: a pair (digit, steps).

The base must be from 2 to 36 inclusive. Any other base gives None.

A step takes the current number, writes it in the given base, adds up its digits as ordinary numbers, and makes that sum the new current number. For example, in base 10 the number 9875 has the digits 9, 8, 7 and 5, so one step turns it into 29. (In bases above 10 a digit can be worth up to 35, and the sum is an ordinary number, not written in the base.)

Start with n and repeat the step while the current number is at least base, that is, while it has more than one digit in the base. When the current number is less than base it is a single digit, and that is the end. The result is Some((digit, steps)) where digit is the final single-digit number and steps is how many steps were done.

So a n that is already below the base gives Some((n, 0)), and that includes n 0. A number equal to the base has two digits, so it still needs a step.

Example: n 9875, base 10 goes 9875, then 29, then 11, then 2. That gives Some((2, 3)).

Example: n 7, base 2 goes 7 (111), then 3 (11), then 2 (10), then 1. That gives Some((1, 3)). N 10, base 10 gives Some((1, 1)).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
