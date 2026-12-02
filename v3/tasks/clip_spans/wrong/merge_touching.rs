// Breaks: ranges that only touch on the outside stay apart. This version merges (1, 3) and (4, 5).
pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut kept: Vec<(u32, u32)> = spans
        .iter()
        .filter(|&&(lo, hi)| lo <= hi && lo <= limit)
        .map(|&(lo, hi)| (lo, hi.min(limit)))
        .collect();
    kept.sort();
    let mut out: Vec<(u32, u32)> = Vec::new();
    for (lo, hi) in kept {
        if let Some(last) = out.last_mut() {
            if lo <= last.1.saturating_add(1) {
                last.1 = last.1.max(hi);
                continue;
            }
        }
        out.push((lo, hi));
    }
    out
}
