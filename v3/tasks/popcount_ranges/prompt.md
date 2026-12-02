Write popcount_ranges.

It takes three u32 values: lo, hi and k. It returns a u64: how many whole numbers x with lo <= x <= hi have exactly k bits set to 1 in their binary form (the number of set bits is also called the popcount). Both ends are included.

- If lo is greater than hi, the range is empty and the result is 0.
- If k is greater than 32, no u32 has that many set bits and the result is 0.
- The number 0 has no set bits, so it is counted only when k is 0 and lo is 0.

The range can be huge: lo 0 and hi u32::MAX is a valid input, and the program must still finish at once. Counting the numbers one by one is too slow. The answer is always exact and always fits a u64.

Example: lo 0, hi 7, k 2 gives 3, for the numbers 3, 5 and 6.

Example: lo 5, hi 6, k 2 gives 2 (5 is 101 and 6 is 110). Lo 6, hi 5, k 2 gives 0 because the range is empty.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
