// Correct answer.
pub fn clamp_add(a: i32, b: i32, lo: i32, hi: i32) -> i32 {
    let (lo, hi) = if lo > hi { (hi, lo) } else { (lo, hi) };
    a.saturating_add(b).clamp(lo, hi)
}
