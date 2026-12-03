// the set bits already fixed by the prefix of n count toward k
fn upto(n: u32, k: u32) -> u64 {
    let mut total = 0;
    for i in (0..32).rev() {
        if (n >> i) & 1 == 1 {
            total += binom(i, k);
        }
    }
    if n.count_ones() == k {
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
    if lo > hi || k > 32 {
        return 0;
    }
    let below = if lo == 0 { 0 } else { upto(lo - 1, k) };
    upto(hi, k) - below
}
