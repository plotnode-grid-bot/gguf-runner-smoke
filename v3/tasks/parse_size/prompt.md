Write parse_size.

It takes a size such as "10KiB", "3 MB" or "512" and returns Option<u64>: the size in bytes. It returns None when the string breaks a rule below.

The string is a number, then optionally one space, then optionally a unit.

- The number is one or more ASCII digits with no leading zero (so 0 is fine and 00 or 007 is not). No sign, no decimal point, no digit separators. It must fit in a u64.
- The unit is spelled exactly as listed, with the same upper and lower case: B (1), KB (1000), MB (1000^2), GB (1000^3), TB (1000^4) and KiB (1024), MiB (1024^2), GiB (1024^3), TiB (1024^4). The number in brackets is the multiplier. Anything else, such as "kb", "K", "Kib", "KIB" or "KBs", is invalid.
- Without a unit the number is already a count of bytes, the same as with B.
- The single space is allowed only between the number and a unit. A space with no unit after it ("512 ") is invalid, two spaces are invalid, and a space at the start or the end of the string is invalid. Tabs and other whitespace are invalid.
- The result is the number times the multiplier. If it does not fit in a u64 the answer is None.

Example: "10KiB" gives Some(10240). "3 MB" gives Some(3000000). "512" gives Some(512).

Example: "1 TiB" gives Some(1099511627776). "0x10" gives None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
