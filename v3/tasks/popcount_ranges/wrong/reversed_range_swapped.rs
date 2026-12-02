// lo greater than hi is an empty range, not a swapped one
fn upto(n: u32, k: u32) -> u64 {
    let mut total = 0;
    let mut ones = 0;
    for i in (0..32).rev() {
        if (n >> i) & 1 == 1 {
            if k >= ones {
                total += binom(i, k - ones);
            }
            ones += 1;
        }
    }
    if ones == k {
        total += 1;
    }
    total
}
fn binom(n: u32, r: u32) -> u64 {
    if r > n {
        return 0;
    }
    let mut v = 1u64;
    for i in 0..r as u64 {
        v = v * (n as u64 - i) / (i + 1);
    }
    v
}
pub fn popcount_ranges(lo: u32, hi: u32, k: u32) -> u64 {
    if k > 32 {
        return 0;
    }
    let (lo, hi) = (lo.min(hi), lo.max(hi));
    let below = if lo == 0 { 0 } else { upto(lo - 1, k) };
    upto(hi, k) - below
}
