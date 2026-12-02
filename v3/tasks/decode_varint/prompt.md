Write decode_varint.

It takes a byte slice that holds a sequence of unsigned variable-length integers, and returns Option<Vec<u64>> with the decoded values in order.

Each integer uses the LEB128 layout. It is one or more bytes. In every byte the low 7 bits are payload and the high bit (0x80) says whether another byte follows (1 means yes). The first byte holds the lowest 7 bits of the value, the next byte the next 7 bits, and so on. The last byte of an integer has its high bit clear. After it, the next integer starts at the next byte.

The whole input must be well formed, otherwise the result is None:
- Truncated: the final byte of the input has its high bit set, so the last integer never ends.
- Overlong: an integer of two or more bytes whose last byte is 0x00. The shortest encoding is required, so 0 is only the single byte 0x00, and [0x80, 0x00] is bad.
- Too big: the value must fit in a u64. An integer may take at most 10 bytes. A tenth byte of 0x80 or more would need an eleventh byte, which is never allowed. A tenth byte of 0x02 to 0x7f would set bits above bit 63. So a tenth byte must be 0x00 (which is overlong, as above) or 0x01.

An empty input gives Some of an empty vector. One bad integer anywhere makes the whole result None.

Example: [0x01, 0x80, 0x01] gives Some([1, 128]).

Example: [0x05, 0x80, 0x00] gives None (the second integer is overlong).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
