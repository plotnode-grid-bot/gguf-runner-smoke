// Breaks: base must equal current. This version never looks at base.
pub fn accept_if_current(current: u64, base: u64) -> Option<u64> {
    let _ = base;
    current.checked_add(1)
}
