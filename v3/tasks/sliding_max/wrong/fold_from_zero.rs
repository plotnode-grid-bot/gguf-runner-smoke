// Breaks: values can be negative. This version starts each maximum at 0.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 {
        return Vec::new();
    }
    (0..v.len())
        .map(|i| v[(i + 1).saturating_sub(w)..=i].iter().fold(0, |m, &x| m.max(x)))
        .collect()
}
