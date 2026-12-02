Write to_base.

It takes a u64 value, a base (u32), a minimum width (usize) and a group size (usize), and returns Option<String>: the value written in that base, with a separator between groups of digits.

The base must be from 2 to 36 inclusive, and the group size must be at least 1. If either rule is broken, the result is None. The minimum width is at most 100.

Digits are 0 to 9, then lowercase a to z for the values 10 to 35. Write the value with no leading zeros, except that the value 0 is the single digit 0. Then, if there are fewer digits than the minimum width, put zero digits on the left until there are exactly min_width digits. The width counts digits only, not separators. Do not cut anything if there are more digits than the width.

Finally, put the separator character _ (underscore) between groups of group digits, counting from the right. The leftmost group may be shorter. There is never a separator at the start or at the end. Padding zeros are digits like any other, so they take part in the grouping. If there are no more digits than the group size, there is no separator.

Example: value 255, base 2, width 0, group 4 gives Some("1111_1111").

Example: value 5, base 2, width 8, group 4 gives Some("0000_0101"). Value 255, base 16, width 0, group 3 gives Some("ff"). Value 5, base 37, width 0, group 3 gives None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
