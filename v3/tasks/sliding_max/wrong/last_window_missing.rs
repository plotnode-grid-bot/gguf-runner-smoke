// Breaks: the last window counts. This version stops one window early.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 || v.is_empty() {
        return Vec::new();
    }
    let w = w.min(v.len());
    v.windows(w)
        .map(|win| win.iter().copied().max().unwrap())
        .take(v.len() - w)
        .collect()
}
