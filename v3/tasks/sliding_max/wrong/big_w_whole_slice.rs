// Breaks: a window larger than v gives the running maximum. This version returns v unchanged.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 {
        return Vec::new();
    }
    if w > v.len() {
        return v.to_vec();
    }
    (0..v.len())
        .map(|i| v[(i + 1).saturating_sub(w)..=i].iter().copied().max().unwrap())
        .collect()
}
