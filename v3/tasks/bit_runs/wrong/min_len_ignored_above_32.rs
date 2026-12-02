// a min_len above 32 returns nothing
pub fn bit_runs(x: u32, min_len: u32) -> Vec<(u32, u32)> {
    let mut runs = Vec::new();
    let mut bit = 0;
    while bit < 32 {
        if (x >> bit) & 1 == 0 {
            bit += 1;
            continue;
        }
        let start = bit;
        while bit < 32 && (x >> bit) & 1 == 1 {
            bit += 1;
        }
        let len = bit - start;
        if len >= min_len.min(32) {
            runs.push((start, len));
        }
    }
    runs.reverse();
    runs
}
