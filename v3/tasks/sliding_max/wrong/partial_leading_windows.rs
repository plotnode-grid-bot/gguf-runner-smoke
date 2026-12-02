// Breaks: only full windows count. This version also reports the shorter windows at the start.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 || v.is_empty() {
        return Vec::new();
    }
    (0..v.len())
        .map(|i| {
            let lo = (i + 1).saturating_sub(w);
            v[lo..=i].iter().copied().max().unwrap()
        })
        .collect()
}
