pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 {
        return Vec::new();
    }
    let mut out = Vec::with_capacity(v.len());
    for i in 0..v.len() {
        // The window ends at i and holds at most w elements.
        let start = (i + 1).saturating_sub(w);
        out.push(v[start..=i].iter().copied().max().unwrap());
    }
    out
}
