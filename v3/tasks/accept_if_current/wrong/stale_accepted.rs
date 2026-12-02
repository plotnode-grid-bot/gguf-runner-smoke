// Breaks: base must equal current. This version also accepts an older base.
pub fn accept_if_current(current: u64, base: u64) -> Option<u64> {
    if base > current {
        return None;
    }
    current.checked_add(1)
}
