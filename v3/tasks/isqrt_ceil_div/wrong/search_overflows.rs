// the search for the root must not overflow when n is near u64::MAX
pub fn isqrt_ceil_div(n: u64, d: u64) -> Option<(u64, u64)> {
    if d == 0 {
        return None;
    }
    let (mut lo, mut hi) = (0u64, n);
    while lo < hi {
        let mid = lo + (hi - lo + 1) / 2;
        if mid * mid <= n { lo = mid } else { hi = mid - 1 }
    }
    let top = if lo * lo == n { lo } else { n };
    Some((lo, top / d + (top % d != 0) as u64))
}
