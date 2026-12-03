// aligns up to 2^63 are allowed
pub fn next_pow2_align(offset: u64, align: u64) -> Option<(u64, u64)> {
    if align == 0 || align > (1 << 62) || align & (align - 1) != 0 {
        return None;
    }
    let rem = offset & (align - 1);
    if rem == 0 {
        return Some((offset, 0));
    }
    let padding = align - rem;
    Some((offset.checked_add(padding)?, padding))
}
