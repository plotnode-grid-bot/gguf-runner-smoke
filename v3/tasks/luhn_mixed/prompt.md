Write luhn_mixed.

It takes a string and returns bool: true when the string is an acceptable card-style number with a correct check digit.

Layout rules, checked first:
- The string may use ASCII digits 0 to 9 only, plus separators. A separator is a single space or a single hyphen. Any other character, including non-ASCII digits and tabs, makes the string invalid.
- If the string has no separator, it is one plain run of digits.
- If it has a separator, then every separator in the string must be the same character (all spaces or all hyphens, never a mix). The separators cut the string into groups. Every group except the last must have exactly 4 digits. The last group must have 1 to 4 digits. So a leading separator, a trailing separator and two separators in a row are all invalid, because they make an empty group.
- Count all digits over all groups. The count must be from 13 to 19 inclusive.
- A number whose digits are all 0 is invalid.

Check digit rule, applied to the digits in order with separators removed: starting from the rightmost digit as position 0, leave the digits at even positions as they are. Double each digit at an odd position (1, 3, 5, from the right). If the doubled value is more than 9, subtract 9 from it. Add everything up. The number is valid when the total is a multiple of 10.

Any failed rule gives false. The empty string gives false.

Example: "4539148803436467" gives true, and "4539 1488 0343 6467" gives true.

Example: "4539-1488 0343 6467" gives false, because separators are mixed.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
