// Breaks: each window is checked on its own. This version keeps a running maximum and never lets an old value drop out.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 {
        return Vec::new();
    }
    let mut out = Vec::new();
    let mut m = i32::MIN;
    for &x in v {
        m = m.max(x);
        out.push(m);
    }
    out
}
