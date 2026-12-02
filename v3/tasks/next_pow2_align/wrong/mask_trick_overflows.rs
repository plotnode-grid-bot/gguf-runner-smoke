// offset + align - 1 can overflow even when the answer fits
pub fn next_pow2_align(offset: u64, align: u64) -> Option<(u64, u64)> {
    if align == 0 || align & (align - 1) != 0 {
        return None;
    }
    let aligned = (offset + (align - 1)) & !(align - 1);
    Some((aligned, aligned - offset))
}
