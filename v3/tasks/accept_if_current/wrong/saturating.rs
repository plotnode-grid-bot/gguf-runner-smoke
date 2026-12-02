// Breaks: an overflowing add returns None. This version saturates and returns Some(u64::MAX).
pub fn accept_if_current(current: u64, base: u64) -> Option<u64> {
    if base != current {
        return None;
    }
    Some(current.saturating_add(1))
}
