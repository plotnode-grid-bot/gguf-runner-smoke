// Breaks: a range with lo past the limit is dropped. This version clamps both ends to the limit and keeps it.
pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut kept: Vec<(u32, u32)> = Vec::new();
    for &(lo, hi) in spans {
        if lo > hi {
            continue;
        }
        kept.push((lo.min(limit), hi.min(limit)));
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
