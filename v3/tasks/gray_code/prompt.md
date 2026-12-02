Write gray_code.

It takes a u64 value, a bit width (u32) and a direction flag to_gray (bool), and returns Option<u64>: the value converted between plain binary and reflected Gray code, within that many bits.

Checks come first, and any failed check gives None:
- The width must be from 1 to 64 inclusive.
- The value must fit in width bits, that is, value < 2^width. Every u64 fits in a width of 64. This check applies in both directions, because the input of the "from Gray" direction is a Gray code word and also has to fit.

When to_gray is true, value is a binary number and the result is its Gray code: every bit of the result is the bit of the value at the same position, XOR the bit of the value one position higher (the top bit, at position width - 1, has no higher bit, so it is copied unchanged).

When to_gray is false, value is a Gray code word and the result is the binary number it stands for. This is the exact inverse of the other direction: the top bit (position width - 1) is copied unchanged, and each lower bit of the result is the bit of the result one position higher, XOR the bit of the value at that position. Bits are numbered from 0 for the least significant bit.

Example: value 5 (101), width 3, to_gray true gives Some(7) (111). Value 7, width 3, to_gray false gives Some(5).

Example: value 8, width 3 gives None in either direction, because 8 needs 4 bits.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
