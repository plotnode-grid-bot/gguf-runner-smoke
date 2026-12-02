Write next_pow2_align.

It takes a u64 offset and a u64 align, and returns Option<(u64, u64)>: the offset moved up to the next aligned position, and the number of padding bytes that were added.

The align value must be a power of two: 1, 2, 4, 8 and so on, up to 2^63. Any other value, including 0, gives None.

The aligned offset is the smallest multiple of align that is greater than or equal to offset. The padding is the aligned offset minus offset. When the offset is already a multiple of align (and that includes an offset of 0), the offset does not move and the padding is 0. A multiple of align means a whole number times align, and 0 counts.

If the aligned offset is larger than u64::MAX the result is None. Only the aligned offset itself matters: an offset that is already aligned near the top of the range is fine, even if adding align minus 1 to it would not fit. A step of the calculation must not overflow or wrap.

Example: offset 13, align 8 gives Some((16, 3)). Offset 16, align 8 gives Some((16, 0)).

Example: offset 5, align 6 gives None, because 6 is not a power of two. Offset u64::MAX, align 2 gives None, because the next multiple of 2 would be 2^64.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
