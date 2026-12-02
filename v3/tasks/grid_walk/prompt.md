Write grid_walk.

It takes a board width, a board height, a list of blocked cells, a start x, a start y, and a moves string. Width, height, x, y, and each blocked coordinate are u32 values. Return Option of the final (x, y).

Columns run from 0 up to but not including width. Rows run from 0 up to but not including height. (0, 0) is the southwest corner. N adds 1 to y. S subtracts 1 from y. E adds 1 to x. W subtracts 1 from x. Apply the moves one at a time, in order.

Return None when width or height is 0, when the start is outside the board, when the start is blocked, when moves contains any character other than the four uppercase letters N, S, E, or W (lowercase letters and spaces are not allowed either), when a step would leave the board, or when a step would land on a blocked cell. Check every step, not only the final cell. Blocked cells may repeat, may be in any order, and may lie outside the board; a blocked cell outside the board changes nothing. An empty moves string returns the start when the start is legal.

Example: width 3, height 2, no blocked cells, start (0, 0), moves NE ends at (1, 1).

Example: width 2, height 2, no blocked cells, start (1, 1), moves N returns None, because the step leaves the board.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
