Write interval_difference.

It takes two lists of half-open ranges, keep and remove, and returns a new list of half-open ranges. Every value is an i32. A range (start, end) stands for the integers x with start <= x < end, so end itself is not in the range. A range with start >= end is empty and adds nothing. Do not swap its ends. Ranges in either list may be in any order, may overlap, may touch, and may repeat. Values can be anywhere in the i32 range, including i32::MIN and i32::MAX; do not overflow.

The result describes every integer that is in at least one keep range and in no remove range. Write it as the shortest possible list of ranges:
- every range in the result has start < end;
- the ranges are sorted by start;
- no two ranges overlap or touch. Ranges that touch, such as (1, 3) and (3, 5), must be joined into (1, 5).

If no integer is left, return an empty list.

Example: keep (0, 10) and remove (3, 5) returns (0, 3) and (5, 10).

Example: keep (0, 2) and (2, 4) with nothing to remove returns the single range (0, 4).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
