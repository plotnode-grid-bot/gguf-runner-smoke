// Breaks the swap rule: does not swap lo and hi, so clamp panics when lo > hi.
pub fn clamp_add(a: i32, b: i32, lo: i32, hi: i32) -> i32 {
    a.saturating_add(b).clamp(lo, hi)
}
