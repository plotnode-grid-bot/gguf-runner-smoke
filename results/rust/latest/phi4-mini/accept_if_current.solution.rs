pub fn accept_if_current(current: u64, base: u64) -> Option<u64> {
    if base == current {
        current.checked_add(1).map(|x| x)
    } else {
        None
    }
}
