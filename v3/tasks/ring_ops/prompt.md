Write ring_ops.

It simulates a bounded buffer that holds at most capacity values, ordered from oldest to newest. It takes the capacity and a string of operations, and returns Result<(Vec<u8>, Vec<u8>), usize>. The buffer starts empty, and so does an output list.

Read the operations one character at a time, from left to right:
- A digit 0 to 9 pushes that value (0 to 9) as the newest value. If the buffer already holds capacity values, first remove the oldest value and throw it away (it does not go to the output). If capacity is 0, a push is an error.
- < removes the oldest value and appends it to the output. It is an error if the buffer is empty.
- > removes the newest value and throws it away. It is an error if the buffer is empty.
- * pushes a copy of the newest value, following the same rule as a digit push (when the buffer is full, the oldest value is thrown away first). It is an error if the buffer is empty.
- A space or a middle dot · (Unicode U+00B7) does nothing.
- Any other character is an error.

At the first error, stop and return Err of the error's position: the number of characters before it in ops, counting characters (Unicode scalar values), not bytes. So the first character has position 0, and · counts as one character.

If there is no error, return Ok((output, buffer)), where output is the list of values in the order < produced them and buffer lists what is left from oldest to newest.

Example: capacity 2 and "123<" returns Ok(([2], [3])), because pushing 3 drops the 1.

Example: capacity 3 and "1>>" returns Err(2).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
