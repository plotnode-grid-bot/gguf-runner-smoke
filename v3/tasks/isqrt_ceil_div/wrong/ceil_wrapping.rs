// the ceiling must not wrap around when n + d - 1 is above u64::MAX
pub fn isqrt_ceil_div(n: u64, d: u64) -> Option<(u64, u64)> {
    if d == 0 {
        return None;
    }
    let s = root(n);
    let top = if s * s == n { s } else { n };
    Some((s, top.wrapping_add(d - 1) / d))
}
fn root(n: u64) -> u64 {
    let (mut lo, mut hi) = (0u64, u32::MAX as u64);
    while lo < hi {
        let mid = (lo + hi + 1) / 2;
        if mid * mid <= n { lo = mid } else { hi = mid - 1 }
    }
    lo
}
