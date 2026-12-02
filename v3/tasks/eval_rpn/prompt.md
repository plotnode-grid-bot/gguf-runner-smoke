Write eval_rpn.

It takes a string holding a reverse Polish (postfix) expression over i64 values and returns Option<i64>.

Tokens are separated by one or more of these characters: space, tab, newline, carriage return. Leading and trailing separators are fine. Any other character belongs to a token, so a vertical tab, a form feed or a non-ASCII space is part of a token and makes it bad.

A token is one of:
- an operator: exactly + or - or * or /
- an integer: an optional single - sign, then one or more ASCII digits. No + sign is allowed. No leading zero is allowed (the only zero is the single digit 0, so 007 and -007 are bad). The text -0 is bad too. The value must fit in an i64, and -9223372036854775808 is allowed. Any other token is bad.

Evaluate left to right with a stack. An integer is pushed. An operator pops the right operand first, then the left operand, and pushes left op right. So "9 4 -" is 5.

All arithmetic is checked. If + - or * overflows an i64, the result is None. Division truncates toward zero (7 / -2 is -3, and -7 / 2 is -3). A zero divisor gives None. i64::MIN divided by -1 overflows, so it gives None.

The result is None when any token is bad, when an operator finds fewer than two values on the stack, or when the stack does not hold exactly one value at the end. Empty input leaves an empty stack, so it gives None.

Example: "3 4 + 2 *" gives Some(14).

Example: "7 -2 /" gives Some(-3).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
