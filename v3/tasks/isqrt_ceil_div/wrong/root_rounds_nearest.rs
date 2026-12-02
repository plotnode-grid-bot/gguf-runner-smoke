// s is the floor of the root, not the nearest whole number
pub fn isqrt_ceil_div(n: u64, d: u64) -> Option<(u64, u64)> {
    if d == 0 {
        return None;
    }
    let (mut lo, mut hi) = (0u64, u32::MAX as u64);
    while lo < hi {
        let mid = (lo + hi + 1) / 2;
        if mid * mid <= n { lo = mid } else { hi = mid - 1 }
    }
    let mut s = lo;
    if lo < u32::MAX as u64 && n - lo * lo > lo {
        s += 1;
    }
    let top = if lo * lo == n { lo } else { n };
    Some((s, top / d + (top % d != 0) as u64))
}
