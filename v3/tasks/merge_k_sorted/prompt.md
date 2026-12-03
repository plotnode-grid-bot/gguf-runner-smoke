Write merge_k_sorted.

It merges several sorted lists of u32 into one list of distinct values, in increasing order, and keeps at most cap of them. It returns Option of the merged vector.

A list counts as sorted when it never decreases from one element to the next. A list may repeat a value next to itself, for example 2, 2, 5. An empty list is sorted. If any list in lists is not sorted, return None. This check covers every list and every element, even those that would fall beyond the cap. It also applies when cap is 0.

If every list is sorted, collect all values of all lists, remove duplicates (a value that appears several times, in one list or in several lists, is kept once), and sort them in increasing order. Then keep only the first cap values. Cutting the result to cap values is not an error: return the shortened vector. A cap of 0 gives Some of an empty vector. A cap of usize::MAX means no limit. An empty lists slice, or only empty lists, gives Some of an empty vector.

Values can be anywhere in the u32 range, including 0 and u32::MAX, and u32::MAX is a normal value.

Example: lists [1, 3, 3, 9], [2, 3, 10] and [] with cap 10 returns Some of 1, 2, 3, 9, 10. With cap 3 it returns Some of 1, 2, 3.

Example: lists [1, 5] and [4, 2] with cap 1 returns None, because the second list is not sorted.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
