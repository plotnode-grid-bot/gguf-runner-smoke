Write parse_ipv4.

It takes a string and returns Option of a u32. The string is an IPv4 address in dotted form, and the result is the address as one number, with the first part in the highest byte.

The rules, all of which must hold:

- The string has exactly four parts separated by single dot characters. So there are exactly three dots. Too few parts, too many parts, an empty part, and two dots in a row are all invalid.
- Each part is a decimal number made only of the ASCII digits 0 to 9. A part has no sign, no spaces and no other characters. The whole string has no spaces either, not even at the ends.
- A part may not start with 0 unless it is exactly the single digit 0. So 0 is fine and 00 and 01 are not.
- Each part must have a value from 0 to 255. A part can be very long, for example a hundred digits, so do not trust a parse to succeed.
- The result is a * 16777216 + b * 65536 + c * 256 + d for the four parts a, b, c and d.

Return None if any rule fails.

Example: "192.168.0.1" returns Some(3232235521).

Example: "1.2.3" returns None. "1.2.3.04" returns None. "255.255.255.255" returns Some(4294967295).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
