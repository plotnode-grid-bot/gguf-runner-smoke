Write apply_inventory.

It takes the starting stock of several items and a list of operations, and returns Option of the final stock.

stock[i] is the count of item i. Each operation is a pair (item, change). The item is an index into stock. The change is a signed i32: positive adds to the count, negative removes from it, and 0 does nothing.

Apply the operations in order, one at a time. The whole list is all or nothing:
- If an item is not a valid index (item >= stock.len()), the list fails.
- If a step would make a count below 0, the list fails. This is checked after every step, so a count that dips below 0 and is repaired by a later step still fails.
- If a step would make a count larger than 4294967295 (u32::MAX), the list fails. A count of exactly 4294967295 is allowed. Do not wrap and do not clamp.

When any step fails, return None, and return nothing from the earlier steps. If every step works, return Some of the new stock. A count that reaches 0 stays in the list as 0. With no operations, return Some of a copy of stock.

Example: stock 5, 0 and operations (0, -2), (1, 4), (0, 1) returns Some of 4, 4.

Example: stock 1 and operations (0, -2), (0, 5) returns None, because the first step would give -1.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
