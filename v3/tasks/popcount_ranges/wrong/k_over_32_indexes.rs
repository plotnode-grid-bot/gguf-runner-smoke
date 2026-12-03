// k above 32 gives 0
fn upto(n: u32, k: u32) -> u64 {
    let mut table = [[0u64; 33]; 33];
    for i in 0..33 {
        table[i][0] = 1;
        for j in 1..=i {
            table[i][j] = table[i - 1][j - 1] + table[i - 1][j];
        }
    }
    let mut total = 0;
    let mut ones = 0;
    for i in (0..32).rev() {
        if (n >> i) & 1 == 1 {
            if k >= ones {
                total += table[i as usize][(k - ones) as usize];
            }
            ones += 1;
        }
    }
    if ones == k {
        total += 1;
    }
    total
}
pub fn popcount_ranges(lo: u32, hi: u32, k: u32) -> u64 {
    if lo > hi {
        return 0;
    }
    let below = if lo == 0 { 0 } else { upto(lo - 1, k) };
    upto(hi, k) - below
}
