// Breaks: a width of 64 holds any u64. This version shifts the value right by 64 to test the fit, which panics.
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
        if v >> w != 0 {
            return None;
        }
        out |= v << used;
        used += w;
    }
    Some(out)
}
