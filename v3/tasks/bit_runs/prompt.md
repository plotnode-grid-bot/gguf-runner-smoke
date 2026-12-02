Write bit_runs.

It takes a u32 value x and a u32 min_len, and returns Vec<(u32, u32)>: the runs of consecutive set (1) bits in x, as pairs (start_bit, length).

Bits are numbered from 0 for the least significant bit up to 31 for the most significant bit. A run is a maximal group of set bits with no clear bit between them. Its start_bit is the number of its lowest bit, and its length is how many bits it has. A run is maximal, so two runs are always separated by at least one clear bit. Bit 31 and bit 0 are not neighbours, so a run never wraps around.

Only runs with length greater than or equal to min_len are returned. A min_len of 0 therefore keeps every run (there is no such thing as a run of length 0). If min_len is larger than 32, nothing is returned.

The pairs are in order of start_bit from the highest to the lowest. So the run nearest the most significant bit comes first.

When x is 0, or when no run is long enough, the result is an empty vector.

Example: x = 0b1101_1100 (220) with min_len 1 gives [(6, 2), (2, 3)].

Example: x = 0b1101_1100 with min_len 3 gives [(2, 3)].

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
