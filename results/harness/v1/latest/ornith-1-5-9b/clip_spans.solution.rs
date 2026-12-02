pub fn clip_spans(ranges: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut kept: Vec<(u32, u32)> = Vec::new();
    for &(lo, hi) in ranges {
        if lo > hi {
            continue;
        }
        if lo > limit {
            continue;
        }
        let hi = hi.min(limit);
        kept.push((lo, hi));
    }
    kept.sort_by(|a, b| a.0.cmp(&b.0).then(a.1.cmp(&b.1)));
    merge(&kept)
}

fn merge(ranges: &[(u32, u32)]) -> Vec<(u32, u32)> {
    let mut out: Vec<(u32, u32)> = Vec::new();
    for &(lo, hi) in ranges {
        if let Some((cur_lo, cur_hi)) = out.last_mut() {
            if lo <= *cur_hi {
                *cur_hi = hi.max(*cur_hi);
                continue;
            }
        }
        out.push((lo, hi));
    }
    out
}
