// Breaks: a window larger than v is shortened to start at index 0. This version returns an empty vector.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 || w > v.len() {
        return Vec::new();
    }
    (0..v.len())
        .map(|i| v[(i + 1).saturating_sub(w)..=i].iter().copied().max().unwrap())
        .collect()
}
