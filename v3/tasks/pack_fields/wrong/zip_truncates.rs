// Breaks: lists of different lengths return None. This version zips them and ignores the extra items.
pub fn pack_fields(widths: &[u32], values: &[u64]) -> Option<u64> {
    let mut out: u64 = 0;
    let mut used: u32 = 0;
    for (&w, &v) in widths.iter().zip(values.iter()) {
        if w == 0 || w > 64 || used + w > 64 {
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
