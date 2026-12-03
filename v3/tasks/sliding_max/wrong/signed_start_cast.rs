// Breaks: w can be usize::MAX. This version computes the start as a signed number, and the cast turns usize::MAX into -1.
pub fn sliding_max(v: &[i32], w: usize) -> Vec<i32> {
    if w == 0 {
        return Vec::new();
    }
    let mut out = Vec::new();
    for i in 0..v.len() {
        let start = (i as isize + 1 - w as isize).max(0) as usize;
        out.push(v[start..=i].iter().copied().max().unwrap());
    }
    out
}
