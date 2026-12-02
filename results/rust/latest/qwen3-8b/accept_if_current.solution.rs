pub fn accept_if_current(current: u64, base: u64) -> Option<u64> {
    if base != current {
        None
    } else {
        let next = current + 1;
        if next > current {
            Some(next)
        } else {
            None
        }
    }
}
