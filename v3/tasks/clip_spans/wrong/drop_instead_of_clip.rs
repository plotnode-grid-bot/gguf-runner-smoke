// Breaks: a range that reaches past the limit is clipped. This version drops it.
pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut kept: Vec<(u32, u32)> = spans
        .iter()
        .copied()
        .filter(|&(lo, hi)| lo <= hi && hi <= limit)
        .collect();
    kept.sort();
    let mut out: Vec<(u32, u32)> = Vec::new();
    for (lo, hi) in kept {
        if let Some(last) = out.last_mut() {
            if lo <= last.1 {
                last.1 = last.1.max(hi);
                continue;
            }
        }
        out.push((lo, hi));
    }
    out
}
