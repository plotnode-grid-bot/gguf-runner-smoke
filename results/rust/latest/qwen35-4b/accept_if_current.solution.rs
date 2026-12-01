pub fn accept_if_current(current: u64, base: u64) -> Option<u64> {
    if current != base {
        return None;
    }
    current.checked_add(1)
}
