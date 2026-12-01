pub fn accept_if_current(current: u64, base: u64) -> Option<u64> {
    if base != current {
        None
    } else {
        u64::checked_add(current, 1)
    }
}
