Write top_k_stable.

It picks the k largest values from a slice of i64 and returns each one with its original index, as pairs (index, value).

Ranking: a larger value ranks higher. When two values are equal, the one with the smaller index ranks higher. This gives every element a different rank, so the k highest are well defined. Values can be any i64, including i64::MIN and i64::MAX, and they can repeat.

Choose exactly the k highest ranked elements. If k is larger than the length, choose all of them. If k is 0 or the slice is empty, return an empty list.

Output order: do not return them in rank order. Return the chosen pairs sorted by index, from the smallest index to the largest.

Example: values 5, 9, 5, 9, 1 and k 3 returns (0, 5), (1, 9), (3, 9). The three highest ranked are the 9 at index 1, the 9 at index 3, and the 5 at index 0 (it beats the 5 at index 2). They are then sorted by index.

Example: values 4, 2 and k 5 returns (0, 4), (1, 2).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
