Write decode_base32.

It decodes a base32 string (RFC 4648 style) and returns Option<Vec<u8>>: the decoded bytes, or None when the string breaks any rule below.

The alphabet has 32 digits. In order, from value 0 to value 31, they are the letters A to Z (A is 0, Z is 25) followed by the digits 2 to 7 (2 is 26, 7 is 31): ABCDEFGHIJKLMNOPQRSTUVWXYZ234567. The digits 0, 1, 8 and 9 are not in the alphabet. The padding character is '='.

Rules:
- Case. The letters may be all upper case or all lower case. A string that contains both an upper case and a lower case letter is invalid. A lower case string means the same as the upper case one. Digits and '=' have no case.
- Padding. The padding characters, if any, are the last characters of the string, and no other '=' appears anywhere. The total length of the string (data characters plus padding) must be a multiple of 8, so padding is required: an unpadded string whose length is not a multiple of 8 is invalid. The number of '=' characters at the end must be 0, 1, 3, 4 or 6 and nothing else. (Those are the only counts that match a final group of 8, 7, 5, 4 or 2 data characters.)
- Characters. Every non-padding character must be in the alphabet. Spaces, newlines and any other character are invalid, and so is a string with a '=' before the last data character.
- Bits. Each data character gives 5 bits, joined from left to right. Every 8 bits make one byte. The bits that are left over at the end (fewer than 8, from the last data character) must all be zero, otherwise the string is invalid.
- The empty string is valid and gives an empty vector.

Example: "MZXW6===" gives Some(b"foo") (the bytes 102, 111, 111). "mzxw6===" gives the same.

Example: "MZXW6" gives None (length 5 is not a multiple of 8). "MZXW7===" gives None (the left-over bits are not zero).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
