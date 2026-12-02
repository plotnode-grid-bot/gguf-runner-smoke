Write sliding_max.

It returns the largest value of every window of w consecutive elements of v, from left to right.

When 1 <= w <= v.len(), the windows are v[0..w], v[1..w+1], and so on, up to the last window that ends at the end of v. There are v.len() - w + 1 of them, and the result has one entry per window, in that order. A window of size 1 gives v itself, and a window of size v.len() gives a single entry.

Two special cases come first:
- If w is 0, the result is an empty vector, whatever v is.
- If w is larger than v.len() (and w is not 0), the window is shortened to the whole slice, so the result holds exactly one entry: the maximum of all of v. If v is empty, there is nothing to take a maximum of, and the result is an empty vector.

Values can be any i32, including i32::MIN and i32::MAX and negative numbers. w can be any usize, including usize::MAX. Do not panic.

Example: v 1, 3, -1, -3, 5, 3, 6, 7 with w 3 returns 3, 3, 5, 5, 6, 7.

Example: v 4, 2 with w 5 returns 4. The same v with w 0 returns an empty vector.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
