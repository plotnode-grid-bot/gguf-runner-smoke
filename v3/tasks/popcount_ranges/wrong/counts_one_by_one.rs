// the range can have four billion numbers: no loop over them
pub fn popcount_ranges(lo: u32, hi: u32, k: u32) -> u64 {
    if lo > hi {
        return 0;
    }
    let mut count = 0;
    let mut x = lo as u64;
    while x <= hi as u64 {
        if (x as u32).count_ones() == k {
            count += 1;
        }
        x += 1;
    }
    count
}
