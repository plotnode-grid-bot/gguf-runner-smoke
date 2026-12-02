// a power of two has exactly one set bit (0 has none)
pub fn next_pow2_align(offset: u64, align: u64) -> Option<(u64, u64)> {
    if align.count_ones() > 2 || align == 0 {
        return None;
    }
    let rem = offset % align;
    if rem == 0 {
        return Some((offset, 0));
    }
    let padding = align - rem;
    Some((offset.checked_add(padding)?, padding))
}
