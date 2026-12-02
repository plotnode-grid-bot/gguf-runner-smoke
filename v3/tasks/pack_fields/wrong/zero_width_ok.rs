// Breaks: a width of 0 returns None. This version accepts it when the value is 0.
pub fn pack_fields(widths: &[u32], values: &[u64]) -> Option<u64> {
    if widths.len() != values.len() {
        return None;
    }
    let mut out: u64 = 0;
    let mut used: u32 = 0;
    for (&w, &v) in widths.iter().zip(values) {
        if w > 64 || used + w > 64 {
            return None;
        }
        if w < 64 && v >> w != 0 {
            return None;
        }
        if w > 0 {
            out |= v << used;
        }
        used += w;
    }
    Some(out)
}
