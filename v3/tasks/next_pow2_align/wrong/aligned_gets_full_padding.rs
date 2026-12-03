// an offset that is already aligned has padding 0
pub fn next_pow2_align(offset: u64, align: u64) -> Option<(u64, u64)> {
    if align == 0 || align & (align - 1) != 0 {
        return None;
    }
    let padding = align - (offset & (align - 1));
    Some((offset.checked_add(padding)?, padding))
}
