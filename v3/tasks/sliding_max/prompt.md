Write sliding_max.

It returns, for every position of v, the largest value among the last w elements up to and including that position.

For each index i of v, from 0 to v.len() - 1 in order, the window of i is the w consecutive elements that end at index i, that is v[i+1-w ..= i]. Near the start of v there are fewer than w elements up to index i. Then the window is shortened and simply starts at index 0, so the window of i is v[0 ..= i]. The result has one entry per index of v, so it has exactly v.len() entries, and each entry is the maximum of its window.

Special cases:
- If w is 0, the result is an empty vector, whatever v is.
- An empty v gives an empty vector.
- w can be larger than v.len(), up to usize::MAX. Then every window is shortened to start at index 0, so entry i is the maximum of v[0 ..= i]. Take care: i + 1 - w would go below zero, so do not compute it that way.

Values can be any i32, including i32::MIN, i32::MAX and negative numbers. Do not panic.

Example: v 1, 3, -1, -3, 5, 3, 6, 7 with w 3 returns 1, 3, 3, 3, 5, 5, 6, 7. The first two entries come from the shortened windows [1] and [1, 3]. From index 2 on, each window holds 3 elements, for example [3, -1, -3] for index 3.

Example: v 4, 2, 5 with w 5 returns 4, 4, 5. The same v with w 0 returns an empty vector.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
