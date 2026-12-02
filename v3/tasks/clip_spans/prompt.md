Write clip_spans.

It takes a list of inclusive ranges and a limit, and returns a new list of inclusive ranges. Each input range and the limit use u32 values. A range is a pair (lo, hi). Both ends are inside the range.

First handle each range on its own. Drop a range when lo is greater than hi. Do not swap the ends. Drop a range when lo is greater than the limit. Otherwise, if hi is greater than the limit, lower hi to the limit. A range with lo equal to the limit is kept.

Sort the ranges that remain by lo, then by hi. Then walk them in that order and merge only ranges that overlap, including when they share an endpoint. Overlap means the next lo is less than or equal to the hi of the range built so far. A merged range keeps the larger hi, so a range inside another one disappears into it. Keep merging into the same range as long as the next range overlaps it. Do not merge ranges that only touch on the outside. (1, 3) and (4, 5) stay two ranges. (1, 3) and (3, 5) become (1, 5). Identical ranges become one range.

Return the merged ranges in that sorted order. An empty input returns an empty list.

Example: (1, 3) and (4, 6) with limit 10 stay (1, 3) and (4, 6).

Example: (1, 3) and (3, 5) with limit 10 become the single range (1, 5).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
