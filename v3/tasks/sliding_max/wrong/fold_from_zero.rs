// Breaks: values can be negative. This version starts each maximum at 0.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 || v.is_empty() {
        return Vec::new();
    }
    let w = w.min(v.len());
    v.windows(w)
        .map(|win| win.iter().fold(0, |m, &x| m.max(x)))
        .collect()
}
