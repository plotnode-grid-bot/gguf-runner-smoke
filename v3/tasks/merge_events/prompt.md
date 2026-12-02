Write merge_events.

It merges two lists of events into one list. An event is a pair (timestamp, id), both u32. The two input lists are a and b.

Each input list must already be sorted by timestamp, from small to large. Equal timestamps next to each other are fine. The ids do not matter for this check. If any event in a list has a timestamp smaller than the timestamp of the event before it, that list is not sorted. If a or b is not sorted, return None. This check comes first, so return None even when the other list is fine and even when the merge would have been easy.

Otherwise return Some of the merged list. Build it by walking both lists from the front, like a merge step:
- If the next event of a and the next event of b are exactly equal (same timestamp and same id), output that event once and consume both.
- Else, if their timestamps differ, output the one with the smaller timestamp.
- Else (same timestamp, different ids), output the event from a first. Do not compare the ids.
- When one list is used up, output the rest of the other list as it is.

Events that are equal inside one list are never removed. Only the two next events, one from each list, can cancel each other as described above.

Example: a = (1, 9), (3, 1) and b = (1, 2), (2, 7) returns Some of (1, 9), (1, 2), (2, 7), (3, 1).

Example: a = (5, 1), (4, 1) returns None, because 4 comes after 5.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
