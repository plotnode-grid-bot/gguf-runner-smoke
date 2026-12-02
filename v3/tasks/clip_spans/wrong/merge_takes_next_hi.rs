// Breaks: a merged range keeps the larger hi. This version takes the next range's hi, so a nested range shrinks it.
pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut kept: Vec<(u32, u32)> = Vec::new();
    for &(lo, hi) in spans {
        if lo > hi || lo > limit {
            continue;
        }
        kept.push((lo, hi.min(limit)));
    }
    kept.sort();
    let mut out: Vec<(u32, u32)> = Vec::new();
    for (lo, hi) in kept {
        if let Some(last) = out.last_mut() {
            if lo <= last.1 {
                last.1 = hi;
                continue;
            }
        }
        out.push((lo, hi));
    }
    out
}
