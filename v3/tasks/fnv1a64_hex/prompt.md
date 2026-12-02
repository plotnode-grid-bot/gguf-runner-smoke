Write fnv1a64_hex.

It takes a byte slice and returns a String. Use FNV-1a 64-bit: start with the u64 value 14695981039346656037. For each byte, in order, first XOR the byte into the value (the byte is an unsigned number from 0 to 255), then multiply the value by 1099511628211 with wrapping arithmetic, so the product is kept modulo 2 to the power 64. Return the final value as lowercase hexadecimal, exactly 16 digits, padded with leading zeros when needed, with no 0x prefix.

Empty input is cbf29ce484222325. The single byte for the letter a is af63dc4c8601ec8c.

Use the standard library only. No main, no tests, no crates.
