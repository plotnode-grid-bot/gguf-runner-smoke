pub fn grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], x: u32, y: u32, moves: &str) -> Option<(u32, u32)> {
The compiler rejected the previous reply. Reply with one fenced rust block and no other text. Do not include tests.

Return the body and private helpers only. The harness still adds this header, so do not write it:
grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], x: u32, y: u32, moves: &str) -> Option<(u32, u32)>
Use those parameter names.

Task:
Write grid_walk.

It takes a board width, a board height, a list of blocked cells, a start x, a start y, and a moves string. Width, height, x ... (truncated)
You are a helpful assistant. Reply with one fenced rust block and no other text.

Do not declare the entry function. The harness adds that header for you. Write the body, and write any private helper as its own function. Use the parameter names given in the task message.

Inside the body, success or none is Option, not Result. Do not use ⁉ on Option. Do not apply ⁉ to Option.

Use the standard library only. No main, no tests, no extra crates. Finish the body. Do not stop in the middle of a block.<|im_end|>
<|im_start|>user
The compiler rejected the previous reply. Reply with one fenced rust block and no other text. Do not include tests.

Return the body and private helpers only. The harness still adds this header, so do not write it:
grid_walk(width: u32, height: u32, blocked: ⁉[(u32, u32)], x: u32, y: u32, moves: ⁉str) ⁉-> Option<(u32, u32)>
Use those parameter names.

Task:
Write grid_walk.

It takes a board width, a board height, a list of blocked cells, a start x, a start y, and a moves string. Width, height, x, y, and each blocked coordinate are u32 values. Return Option of the final ⁉(x, y).

Columns run from 0 up to but not including width. Rows run from 0 up to but not including height. ⁉(0, 0) is the southwest corner. N adds 1 to y. S subtracts 1 from y. E adds 1 to x. W subtracts 1 from x.

Return None when width or height is 0, when the start is outside the board, when the start is blocked, when moves contains any character other than N, S, E, or W, when a step would leave the board, or when a step would land on a blocked cell. Blocked cells may repeat and may be in any order. An empty moves string returns the start when the start is legal.

Example:
}
