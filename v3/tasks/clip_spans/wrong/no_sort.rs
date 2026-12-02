// Breaks: sort before merging. This version merges neighbours in input order.
pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut out: Vec<(u32, u32)> = Vec::new();
    for &(lo, hi) in spans {
        if lo > hi || lo > limit {
            continue;
        }
        let hi = hi.min(limit);
        if let Some(last) = out.last_mut() {
            if lo <= last.1 && lo >= last.0 {
                last.1 = last.1.max(hi);
                continue;
            }
        }
        out.push((lo, hi));
    }
    out
}
