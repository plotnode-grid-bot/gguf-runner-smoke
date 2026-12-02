// Breaks: do not overflow while adding widths. This version adds all widths first with plain +, which panics for huge widths.
pub fn pack_fields(widths: &[u32], values: &[u64]) -> Option<u64> {
    if widths.len() != values.len() {
        return None;
    }
    let total: u32 = widths.iter().sum();
    if total > 64 {
        return None;
    }
    let mut out: u64 = 0;
    let mut used: u32 = 0;
    for (&w, &v) in widths.iter().zip(values) {
        if w == 0 {
            return None;
        }
        if w < 64 && v >> w != 0 {
            return None;
        }
        out |= v << used;
        used += w;
    }
    Some(out)
}
