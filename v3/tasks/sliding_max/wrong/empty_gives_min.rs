// Breaks: an empty v gives an empty vector. This version returns one entry.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 {
        return Vec::new();
    }
    if v.is_empty() {
        return vec![i32::MIN];
    }
    (0..v.len())
        .map(|i| v[(i + 1).saturating_sub(w)..=i].iter().copied().max().unwrap())
        .collect()
}
