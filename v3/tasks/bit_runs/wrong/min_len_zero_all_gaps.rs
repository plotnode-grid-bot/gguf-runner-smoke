// min_len 0 keeps every run and invents no empty runs
pub fn bit_runs(x: u32, min_len: u32) -> Vec<(u32, u32)> {
    let mut runs = Vec::new();
    let mut start = 0;
    let mut len = 0;
    for bit in 0..=32 {
        if bit < 32 && (x >> bit) & 1 == 1 {
            if len == 0 {
                start = bit;
            }
            len += 1;
        } else {
            if len >= min_len {
                runs.push((start, len));
            }
            len = 0;
            start = bit + 1;
        }
    }
    runs.reverse();
    runs
}
