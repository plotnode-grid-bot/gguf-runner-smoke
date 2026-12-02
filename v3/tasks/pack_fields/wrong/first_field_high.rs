// Breaks: the first field takes the lowest bits. This version puts the first field highest.
pub fn pack_fields(widths: &[u32], values: &[u64]) -> Option<u64> {
    if widths.len() != values.len() {
        return None;
    }
    let mut out: u64 = 0;
    let mut used: u32 = 0;
    for (&w, &v) in widths.iter().zip(values) {
        if w == 0 || w > 64 || used + w > 64 {
            return None;
        }
        if w < 64 && v >> w != 0 {
            return None;
        }
        out = if w == 64 { v } else { (out << w) | v };
        used += w;
    }
    Some(out)
}
