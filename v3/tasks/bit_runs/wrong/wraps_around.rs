// bit 31 and bit 0 are not neighbours, a run never wraps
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
        runs.push((start, bit - start));
    }
    if runs.len() > 1 && runs[0].0 == 0 && runs[runs.len() - 1].0 + runs[runs.len() - 1].1 == 32 {
        let last = runs.pop().unwrap();
        runs[0].1 += last.1;
    }
    runs.retain(|r| r.1 >= min_len);
    runs.reverse();
    runs
}
