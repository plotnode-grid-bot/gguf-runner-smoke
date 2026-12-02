pub fn pack_fields(widths: &[u32], values: &[u64]) -> Option<u64> {
    if widths.len() != values.len() {
        return None;
    }
    let mut out: u64 = 0;
    let mut used: u32 = 0;
    for (&w, &v) in widths.iter().zip(values) {
        // used <= 64 and w <= 64 here, so used + w cannot overflow.
        if w == 0 || w > 64 || used + w > 64 {
            return None;
        }
        if w < 64 && v >> w != 0 {
            return None;
        }
        // used + w <= 64 and w >= 1, so used <= 63 and the shift is valid.
        out |= v << used;
        used += w;
    }
    Some(out)
}
