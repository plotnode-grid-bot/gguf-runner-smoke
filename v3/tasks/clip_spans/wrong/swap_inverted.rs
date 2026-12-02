// Breaks: an inverted range is dropped. This version swaps its ends and keeps it.
pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut kept: Vec<(u32, u32)> = Vec::new();
    for &(a, b) in spans {
        let (lo, hi) = if a <= b { (a, b) } else { (b, a) };
        if lo > limit {
            continue;
        }
        kept.push((lo, hi.min(limit)));
    }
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
