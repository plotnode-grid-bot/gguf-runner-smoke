Write add_fractions.

It takes two fractions, each a pair (numerator, denominator) of i64, and returns Option<(i64, i64)> holding their exact sum as a fraction.

The inputs are not required to be in lowest terms, and a denominator may be negative. The sum must be exact, as a mathematical value. Do not let an intermediate product overflow and spoil an answer that fits.

The result is in lowest terms: numerator and denominator have no common factor above 1. The denominator is always positive. The sign lives in the numerator. A sum of zero is (0, 1).

The result is None when either input denominator is 0, and when the final numerator or the final denominator (after reducing and fixing the sign) does not fit in an i64. A value that is only too big before reducing is not a problem. For example (-9223372036854775808, -1) is the number 9223372036854775808, which does not fit, but (-9223372036854775808, -9223372036854775808) is just 1.

Example: (1, 2) + (1, 3) gives Some((5, 6)).

Example: (1, -2) + (1, 3) gives Some((-1, 6)).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
