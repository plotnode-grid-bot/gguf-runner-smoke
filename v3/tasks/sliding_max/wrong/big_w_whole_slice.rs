// Breaks: a window larger than v gives one maximum. This version returns v unchanged.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 || v.is_empty() {
        return Vec::new();
    }
    if w > v.len() {
        return v.to_vec();
    }
    v.windows(w)
        .map(|win| win.iter().copied().max().unwrap())
        .collect()
}
