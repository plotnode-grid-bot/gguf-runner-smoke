Write crc8_bits.

It takes a byte slice and returns a u8: a small checksum made by the exact steps below. The numbers are written in hexadecimal.

1. Keep one 8-bit register r. It starts at 0x5A.
2. Look at the bytes in order. A byte equal to 0xFF ends the data: that byte is still used, but every byte after it is ignored. If there is no 0xFF byte, all bytes are used.
3. For each byte that is used, do this:
   a. Set r = r XOR byte.
   b. Repeat 8 times: if the lowest bit of r (r AND 1) is 1, set r = (r shifted right by 1) XOR 0xD6. If the lowest bit is 0, set r = r shifted right by 1. Shifting right moves every bit one place towards the least significant end, and a 0 comes in at the top.
4. When all used bytes are done, the result is r XOR 0x3C.

An empty slice has no bytes, so the result is 0x5A XOR 0x3C, which is 0x66. The register always stays within 8 bits.

Example: the data [0x01] gives 0x1A. The register goes 0x5A, then 0x5B after step a. The eight rounds of step b give 0xFB, 0xAB, 0x83, 0x97, 0x9D, 0x98, 0x4C and 0x26, and 0x26 XOR 0x3C is 0x1A.

Example: the data [0x01, 0xFF, 0x02] gives 0x86, and so does [0x01, 0xFF]. The byte 0x02 comes after the first 0xFF and is ignored.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
