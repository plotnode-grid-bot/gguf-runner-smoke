// Breaks: an overflowing add returns None. This version wraps u64::MAX around to 0.
pub fn accept_if_current(current: u64, base: u64) -> Option<u64> {
    if base != current {
        return None;
    }
    Some(current.wrapping_add(1))
}
