// Breaks: a value of 2 to the power of its width does not fit. This version lets it through.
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
        if w < 64 && v > (1u64 << w) {
            return None;
        }
        out |= v << used;
        used += w;
    }
    Some(out)
}
