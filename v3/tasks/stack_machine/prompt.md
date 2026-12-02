Write stack_machine.

It runs a tiny program on a stack of u32 values and returns Option of the final stack. The stack starts empty. Each instruction is a pair (op, n) of a u8 and a u32. Run the instructions in order.

Op codes:
- 0 is push: put n on top of the stack.
- 1 is pop: remove the top value. n is ignored.
- 2 is dup: push a copy of the top value. n is ignored.
- 3 is swap: exchange the top two values. n is ignored.
- 4 is add: remove the top two values and push their sum. n is ignored.

Any other op code is an error.

The stack may hold at most 8 values. A push or a dup that would make the stack hold 9 values is an error. Holding exactly 8 is fine.

These are also errors: pop or dup on an empty stack, swap or add with fewer than two values, and an add whose sum is larger than 4294967295 (u32::MAX). A sum of exactly 4294967295 is fine. Do not wrap and do not clamp.

On the first error, stop and return None. If the program ends with no error, return Some of the stack, from the bottom value to the top value. An empty program returns Some of an empty list.

Example: push 2, push 3, add, dup returns Some of 5, 5.

Example: push 1, swap returns None, because swap needs two values.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
