pub fn clip_spans(ranges: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut clipped: Vec<(u32, u32)> = Vec::new();
    for (lo, hi) in ranges {
        if *lo > *hi {
            continue;
        }
        if *lo > limit {
            continue;
        }
        let hi = (*hi).min(limit);
        clipped.push((*lo, hi));
    }
    clipped.sort_by(|a, b| a.0.cmp(&b.0).then(a.1.cmp(&b.1)));
    let mut merged: Vec<(u32, u32)> = Vec::new();
    for (lo, hi) in clipped {
        if let Some((mlo, mhi)) = merged.last_mut() {
            if lo <= *mhi {
                *mhi = (*hi).max(*mhi);
                continue;
            }
        }
        merged.push((lo, hi));
    }
    merged
}
