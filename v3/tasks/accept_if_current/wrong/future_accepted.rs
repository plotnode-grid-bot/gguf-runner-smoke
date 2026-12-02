// Breaks: base must equal current. This version also accepts a base from the future.
pub fn accept_if_current(current: u64, base: u64) -> Option<u64> {
    if base < current {
        return None;
    }
    current.checked_add(1)
}
