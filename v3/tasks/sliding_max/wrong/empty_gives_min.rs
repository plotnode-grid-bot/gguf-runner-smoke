// Breaks: an empty v gives an empty vector. This version returns one entry.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 {
        return Vec::new();
    }
    if v.is_empty() {
        return vec![i32::MIN];
    }
    let w = w.min(v.len());
    v.windows(w)
        .map(|win| win.iter().copied().max().unwrap())
        .collect()
}
