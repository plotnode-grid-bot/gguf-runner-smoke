// Breaks: w 0 gives an empty vector. This version has no check for w 0, so every window is empty and max() is None.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    (0..v.len())
        .map(|i| v[(i + 1).saturating_sub(w)..=i].iter().copied().max().unwrap())
        .collect()
}
