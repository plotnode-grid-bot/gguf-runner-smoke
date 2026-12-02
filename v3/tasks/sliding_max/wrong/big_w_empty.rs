// Breaks: a window larger than v is shortened to the whole slice. This version returns an empty vector.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 || v.is_empty() {
        return Vec::new();
    }
    if w > v.len() {
        return Vec::new();
    }
    v.windows(w)
        .map(|win| win.iter().copied().max().unwrap())
        .collect()
}
