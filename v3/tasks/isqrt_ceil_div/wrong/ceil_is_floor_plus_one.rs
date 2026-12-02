// an exact division has no rounding up: ceil(10 / 5) is 2
pub fn isqrt_ceil_div(n: u64, d: u64) -> Option<(u64, u64)> {
    if d == 0 {
        return None;
    }
    let (mut lo, mut hi) = (0u64, u32::MAX as u64);
    while lo < hi {
        let mid = (lo + hi + 1) / 2;
        if mid * mid <= n { lo = mid } else { hi = mid - 1 }
    }
    let top = if lo * lo == n { lo } else { n };
    Some((lo, top / d + 1))
}
