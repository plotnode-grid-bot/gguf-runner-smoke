// bit 31 is the last bit; shifting by 32 must not happen
pub fn bit_runs(x: u32, min_len: u32) -> Vec<(u32, u32)> {
    let mut runs = Vec::new();
    let mut bit = 0;
    while bit < 32 {
        if (x >> bit) & 1 == 0 {
            bit += 1;
            continue;
        }
        let start = bit;
        while (x >> bit) & 1 == 1 {
            bit += 1;
        }
        let len = bit - start;
        if len >= min_len {
            runs.push((start, len));
        }
    }
    runs.reverse();
    runs
}
