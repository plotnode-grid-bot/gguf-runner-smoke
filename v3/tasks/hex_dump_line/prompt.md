Write hex_dump_line.

It takes one line of a hex dump and returns Option of a pair: the offset as a u32 and the list of bytes. A line looks like "0010: 48 65 6c 6c 6f".

The format is strict. All of these must hold:

- The line starts with exactly four hexadecimal digits for the offset, then a colon.
- After the colon come the bytes. Each byte is exactly one space followed by exactly two hexadecimal digits. There is nothing else: no extra spaces, no tabs, no space or other character at the end of the line, and no text before the offset.
- A hexadecimal digit is 0 to 9, a to f or A to F. Both cases are fine and can be mixed. A sign such as + or - is not a hexadecimal digit.
- A line must hold at least 1 byte and at most 16 bytes.
- The offset plus the number of bytes may not be more than 65536. The offset is the position of the first byte, so the line "ffff: 7a" is fine and "ffff: 7a 7b" is not. The offset itself does not have to be a multiple of 16.

If any rule fails, return None. Otherwise return Some((offset, bytes)), where the offset is the value of the four digits and the bytes are the values of the byte digits in order.

Example: "0010: 48 65 6c 6c 6f" returns Some((16, vec![72, 101, 108, 108, 111])).

Example: "0010: 48  65" returns None because of the double space. "0010:" returns None because there are no bytes. "00FF: aB" returns Some((255, vec![171])).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
