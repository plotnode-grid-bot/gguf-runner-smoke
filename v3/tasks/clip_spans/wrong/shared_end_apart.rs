// Nearly right. Breaks only the shared-endpoint rule: (1, 3) and (3, 5) must merge, but this uses < instead of <=.
pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut kept: Vec<(u32, u32)> = Vec::new();
    for &(lo, hi) in spans {
        if lo > hi || lo > limit {
            continue;
        }
        kept.push((lo, hi.min(limit)));
    }
    kept.sort();
    kept.dedup();
    let mut out: Vec<(u32, u32)> = Vec::new();
    for (lo, hi) in kept {
        if let Some(last) = out.last_mut() {
            if lo < last.1 || lo == last.0 {
                last.1 = last.1.max(hi);
                continue;
            }
        }
        out.push((lo, hi));
    }
    out
}
