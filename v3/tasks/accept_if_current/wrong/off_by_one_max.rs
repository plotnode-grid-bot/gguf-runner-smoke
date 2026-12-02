// Nearly right. Breaks only at u64::MAX - 1: it treats that value as overflowing too.
pub fn accept_if_current(current: u64, base: u64) -> Option<u64> {
    if base != current || current >= u64::MAX - 1 {
        return None;
    }
    Some(current + 1)
}
