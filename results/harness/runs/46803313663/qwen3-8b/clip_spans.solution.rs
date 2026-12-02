pub fn clip_spans(ranges: &[(u32, u32)], limit: u32) -> Option<Vec<(u32, u32)>> {
    let mut clipped = Vec::new();
    for &(lo, hi) in ranges {
        if lo > hi {
            continue;
        }
        if lo > limit {
            continue;
        }
        let hi = std::cmp::min(hi, limit);
        clipped.push((lo, hi));
    }
    if clipped.is_empty() {
        return None;
    }
    clipped.sort_by(|a, b| {
        a.0.partial_cmp(&b.0).unwrap_or(std::cmp::Ordering::Equal)
    });
    let mut merged = Vec::new();
    for &(lo, hi) in &clipped {
        if merged.is_empty() || merged.last().unwrap().1 < lo {
            merged.push((lo, hi));
        } else {
            let last = merged.last_mut().unwrap();
            last.1 = std::cmp::max(last.1, hi);
        }
    }
    Some(merged)
}
