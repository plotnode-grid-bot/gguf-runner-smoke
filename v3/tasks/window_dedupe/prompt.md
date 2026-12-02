Write window_dedupe.

It removes repeated values that are close together, and returns the items that are kept, in their original order.

Go through items from the front. For each item, look at the last w items that were kept so far (fewer, if fewer have been kept). If any of them equals this item, remove this item. Otherwise keep it.

Only kept items count in the window. A removed item is not part of any window, and it does not push older items out of the window. Values far apart are not related, so the same value can be kept again once it has left the window.

If w is 0, the window is empty, so nothing is ever removed and every item is kept. If w is very large, the window is every kept item so far. Do not panic for any w, including usize::MAX.

Example: items 1, 2, 1, 1, 3, 1 with w 2 returns 1, 2, 3, 1. The second and third 1 are removed because 1 is among the last two kept items. The last 1 is kept because the last two kept items are 2 and 3.

Example: items 4, 4, 4 with w 0 returns 4, 4, 4.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
