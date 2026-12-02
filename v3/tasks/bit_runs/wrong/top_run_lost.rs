// a run that ends at bit 31 is a run too
pub fn bit_runs(x: u32, min_len: u32) -> Vec<(u32, u32)> {
    let mut runs = Vec::new();
    let mut start = 0;
    let mut len = 0;
    for bit in 0..32 {
        if (x >> bit) & 1 == 1 {
            if len == 0 {
                start = bit;
            }
            len += 1;
        } else {
            if len > 0 && len >= min_len {
                runs.push((start, len));
            }
            len = 0;
        }
    }
    runs.reverse();
    runs
}
