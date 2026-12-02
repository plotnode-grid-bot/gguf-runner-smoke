// Breaks: the largest value counts. This version takes the smallest.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 {
        return Vec::new();
    }
    (0..v.len())
        .map(|i| v[(i + 1).saturating_sub(w)..=i].iter().copied().min().unwrap())
        .collect()
}
