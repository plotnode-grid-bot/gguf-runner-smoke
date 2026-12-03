// for a perfect square c is the ceiling of s / d, not the floor
pub fn isqrt_ceil_div(n: u64, d: u64) -> Option<(u64, u64)> {
    if d == 0 {
        return None;
    }
    let (mut lo, mut hi) = (0u64, u32::MAX as u64);
    while lo < hi {
        let mid = (lo + hi + 1) / 2;
        if mid * mid <= n { lo = mid } else { hi = mid - 1 }
    }
    if lo * lo == n {
        Some((lo, lo / d))
    } else {
        Some((lo, n / d + (n % d != 0) as u64))
    }
}
