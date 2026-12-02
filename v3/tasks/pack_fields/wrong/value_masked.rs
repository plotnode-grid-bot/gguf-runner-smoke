// Breaks: a value that does not fit is rejected. This version masks it down to its width.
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
        let v = if w < 64 { v & ((1u64 << w) - 1) } else { v };
        out |= v << used;
        used += w;
    }
    Some(out)
}
