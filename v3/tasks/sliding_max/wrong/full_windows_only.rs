// Breaks: the shortened windows at the start count. This version reports only full windows (slice::windows).
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 || v.is_empty() {
        return Vec::new();
    }
    let w = w.min(v.len());
    v.windows(w)
        .map(|win| win.iter().copied().max().unwrap())
        .collect()
}
