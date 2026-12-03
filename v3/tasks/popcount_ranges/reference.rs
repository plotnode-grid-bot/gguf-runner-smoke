// Numbers x in 0..=n with exactly k set bits.
fn upto(n: u32, k: u32, c: &[[u64; 34]; 33]) -> u64 {
    let mut total = 0;
    let mut ones = 0;
    for i in (0..32).rev() {
        if (n >> i) & 1 == 1 {
            // Put a 0 here and choose the remaining bits freely below.
            if k >= ones {
                total += c[i as usize][(k - ones) as usize];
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
    if lo > hi || k > 32 {
        return 0;
    }
    // c[i][j] is the number of ways to pick j positions out of i.
    let mut c = [[0u64; 34]; 33];
    for i in 0..33 {
        c[i][0] = 1;
        for j in 1..34 {
            if i > 0 {
                c[i][j] = c[i - 1][j - 1] + c[i - 1][j];
            }
        }
    }
    let below = if lo == 0 { 0 } else { upto(lo - 1, k, &c) };
    upto(hi, k, &c) - below
}
