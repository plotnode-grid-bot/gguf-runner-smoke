// Breaks: w 0 gives an empty vector. This version treats it as 1.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    let w = w.max(1);
    (0..v.len())
        .map(|i| v[(i + 1).saturating_sub(w)..=i].iter().copied().max().unwrap())
        .collect()
}
