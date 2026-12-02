Write pack_fields.

It packs several unsigned values into one u64. It takes a list of bit widths and a list of values, and returns Option<u64>.

Field i has widths[i] bits and holds values[i]. The first field takes the lowest bits, starting at bit 0. Each next field sits directly above the previous one, with no gap. Bits above the last field are 0.

Return None when any of these holds:
- the two lists have different lengths;
- a width is 0 or greater than 64;
- the widths add up to more than 64 (exactly 64 is allowed); widths can be as large as u32::MAX, so do not overflow while adding;
- a value does not fit in its width, that is, the value is 2 to the power of its width or more. A width of 64 holds any u64. Do not cut a value down to fit; reject it.

Otherwise return Some of the packed value. Two empty lists return Some(0).

Example: widths [4, 4] and values [1, 2] return Some(33), because 1 + 2 * 16 = 33.

Example: widths [3] and values [8] return None, because 8 does not fit in 3 bits.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
