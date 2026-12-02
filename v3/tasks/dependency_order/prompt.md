Write dependency_order.

It orders tasks so that every task comes after the tasks it depends on. ids lists the task ids (u32). A task id may appear more than once in ids, and it still counts as one task. deps is a list of pairs (a, b), which means task a depends on task b, so b must come before a. The same pair may appear more than once, and that changes nothing.

Return Option of a vector that holds every distinct task id exactly once.

Return None in these cases:
- a pair in deps names an id that is not in ids, in either position;
- the dependencies contain a cycle. A task that depends on itself, a pair (a, a), is a cycle.

An unknown id gives None even if the rest is fine, and even if a cycle also exists (both give None anyway).

When the result exists, build it like this. Repeat until all tasks are placed: among the tasks that are not placed yet and whose dependencies are all placed already, choose the one with the smallest id, and place it next. A task with no dependencies is ready from the start. So whenever several tasks are ready, the smallest id goes first, and this choice is made again after every placement. This is not the same as putting the ids in sorted order and fixing it up, and it is not a depth-first order.

Empty ids with empty deps returns Some of an empty vector. Ids can be anywhere in the u32 range.

Example: ids 3, 1, 2, 4 with deps (3, 1) and (2, 4) returns Some of 1, 3, 4, 2. First 1 and 4 are ready, and 1 is smaller. Then 3, 4 are ready and 3 is smaller. Then 4, and last 2.

Example: ids 1, 2 with deps (1, 2) and (2, 1) returns None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
