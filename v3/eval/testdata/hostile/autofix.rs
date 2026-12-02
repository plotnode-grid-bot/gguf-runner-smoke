// Compiles only after the compiler's own fix: `s` must be `let mut`.
pub fn clamp_add(a: i32, b: i32, lo: i32, hi: i32) -> i32 {
    let (lo, hi) = if lo > hi { (hi, lo) } else { (lo, hi) };
    let s;
    s = a.saturating_add(b);
    s = s.clamp(lo, hi);
    s
}
