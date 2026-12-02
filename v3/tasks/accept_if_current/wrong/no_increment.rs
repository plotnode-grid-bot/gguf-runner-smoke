// Breaks: the result is current plus one. This version returns current unchanged.
pub fn accept_if_current(current: u64, base: u64) -> Option<u64> {
    if base != current || current == u64::MAX {
        return None;
    }
    Some(current)
}
