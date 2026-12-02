// Breaks: a window holds w elements. This version takes w + 1 (from index i - w).
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 {
        return Vec::new();
    }
    (0..v.len())
        .map(|i| v[i.saturating_sub(w)..=i].iter().copied().max().unwrap())
        .collect()
}
