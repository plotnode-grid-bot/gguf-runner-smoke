Write expand_ranges.

It takes a string s such as "1-3,7,10-12" and a limit max_len, and returns Option<Vec<u32>>: every number the string names, sorted from smallest to largest, with no duplicates. It returns None when any rule below is broken.

- The empty string (zero characters) is valid and gives Some of an empty vector. Any other string is split on commas into items.
- An item may have any number of ASCII spaces (and only spaces) at its start and at its end. Those spaces are ignored. After that, the item must be either one number N, or two numbers joined by one dash, N-M.
- A number is one or more ASCII digits. Leading zeros are allowed ("007" is 7, and any number of zeros is fine). No sign, no decimal point, no other character. A number must be at most 4294967295, otherwise the result is None.
- No space is allowed inside an item, so "1 - 3" and "1 2" are invalid. Spaces next to a comma are fine: "1, 2 ,3" is valid.
- An empty item is invalid. That covers "1,,2", a leading comma, a trailing comma, and an item that is only spaces.
- N-M names every number from N to M inclusive. When N is greater than M the two are swapped first, so "5-3" means 3, 4 and 5. "4-4" names just 4.
- A number named twice (by any items, in any way) appears once in the result.
- max_len limits the size of the final result: if the sorted, de-duplicated result would have more than max_len numbers the answer is None. Exactly max_len numbers is fine. A single item that alone names more than max_len numbers is None too, and this must be decided without building the list: "0-4294967295" is a valid range but must not be expanded when max_len is small.

When two rules could both apply, a malformed item always gives None, even if the result would also be too long.

Example: "1-3,7,10-12" with max_len 100 gives Some([1, 2, 3, 7, 10, 11, 12]).

Example: "5-3, 4,4" with max_len 3 gives Some([3, 4, 5]). With max_len 2 it gives None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
