// u64::MAX is aligned for an align of 1, so it is a valid answer
pub fn next_pow2_align(offset: u64, align: u64) -> Option<(u64, u64)> {
    if align == 0 || align & (align - 1) != 0 || offset == u64::MAX {
        return None;
    }
    let rem = offset & (align - 1);
    if rem == 0 {
        return Some((offset, 0));
    }
    let padding = align - rem;
    Some((offset.checked_add(padding)?, padding))
}
