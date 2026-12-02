// Breaks: w 0 gives an empty vector. This version treats it as 1.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if v.is_empty() {
        return Vec::new();
    }
    let w = w.max(1);
    let w = w.min(v.len());
    v.windows(w)
        .map(|win| win.iter().copied().max().unwrap())
        .collect()
}
