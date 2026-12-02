// Breaks: w can be usize::MAX. This version computes i + w for the next window and overflows.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 || v.is_empty() {
        return Vec::new();
    }
    let mut out = Vec::new();
    let mut i = 0;
    while i == 0 || i + w <= v.len() {
        let end = if i == 0 { w.min(v.len()) } else { i + w };
        out.push(v[i..end].iter().copied().max().unwrap());
        i += 1;
    }
    out
}
