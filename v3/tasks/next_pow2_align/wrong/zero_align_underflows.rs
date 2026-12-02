// an align of 0 gives None
pub fn next_pow2_align(offset: u64, align: u64) -> Option<(u64, u64)> {
    if align & align.wrapping_sub(1) != 0 {
        return None;
    }
    let rem = offset & (align - 1);
    if rem == 0 {
        return Some((offset, 0));
    }
    let padding = align - rem;
    Some((offset.checked_add(padding)?, padding))
}
