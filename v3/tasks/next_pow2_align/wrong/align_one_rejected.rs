// an align of 1 is a power of two (2^0)
pub fn next_pow2_align(offset: u64, align: u64) -> Option<(u64, u64)> {
    if align < 2 || align & (align - 1) != 0 {
        return None;
    }
    let rem = offset & (align - 1);
    if rem == 0 {
        return Some((offset, 0));
    }
    let padding = align - rem;
    Some((offset.checked_add(padding)?, padding))
}
