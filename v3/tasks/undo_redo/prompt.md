Write undo_redo.

It replays a log of operations on one u32 register and returns the final value of the register. The register starts at start. Each operation is a pair (op, v) of a u8 and a u32.

Op codes:
- 0 is Set: use v as the new value.
- 1 is Undo: v is ignored.
- 2 is Redo: v is ignored.
- Any other op code does nothing at all.

There are two lists of old values: the undo list and the redo list. Both start empty. The newest entry of each list is the one that is used first.

- Set: push the current value on the undo list, then make v the current value, then clear the redo list. This happens even when v equals the current value.
- Undo: if the undo list is empty, nothing happens. Otherwise push the current value on the redo list, then take the newest entry off the undo list and make it the current value.
- Redo: if the redo list is empty, nothing happens. Otherwise push the current value on the undo list, then take the newest entry off the redo list and make it the current value.

The undo list holds at most 3 entries. Whenever a push would make it hold a 4th, drop its oldest entry first, so the 3 newest remain. This applies to the pushes made by Set and by Redo. The redo list has no limit.

So a Redo is only possible right after Undo operations, and a Set cancels all redo.

Example: start 0 and the log Set 5, Set 6, Undo, Undo, Redo returns 5. Undo gives 5, Undo gives 0, Redo gives 5.

Example: start 1 and the log Set 2, Undo, Set 3, Redo returns 3. The Set 3 cleared the redo list, so the Redo does nothing.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
