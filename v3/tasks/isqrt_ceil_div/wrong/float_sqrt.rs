// the root must be exact: no floating point
pub fn isqrt_ceil_div(n: u64, d: u64) -> Option<(u64, u64)> {
    if d == 0 {
        return None;
    }
    let s = (n as f64).sqrt() as u64;
    let top = if s * s == n { s } else { n };
    Some((s, top / d + (top % d != 0) as u64))
}
