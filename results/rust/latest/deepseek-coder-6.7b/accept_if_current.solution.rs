pub fn accept_if_current(current: u64, base: u64) -> Option<u64> {
    if base != current {
        None
    } else {
        let next = current.checked_add(1);
        next
    }
}
