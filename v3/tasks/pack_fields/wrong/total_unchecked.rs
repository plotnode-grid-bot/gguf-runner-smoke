// Breaks: widths may add up to at most 64. This version never checks the total.
pub fn pack_fields(widths: &[u32], values: &[u64]) -> Option<u64> {
    if widths.len() != values.len() {
        return None;
    }
    let mut out: u64 = 0;
    let mut used: u32 = 0;
    for (&w, &v) in widths.iter().zip(values) {
        if w == 0 || w > 64 {
            return None;
        }
        if w < 64 && v >> w != 0 {
            return None;
        }
        out |= v.checked_shl(used).unwrap_or(0);
        used = used.saturating_add(w);
    }
    Some(out)
}
