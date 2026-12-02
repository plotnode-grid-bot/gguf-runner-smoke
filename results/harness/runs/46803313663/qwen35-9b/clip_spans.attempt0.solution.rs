pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut result: Vec<(u32, u32)> = spans
        .iter()
        .filter_map(|(lo, hi)| {
            if lo > hi {
                None
            } else if lo > limit {
                None
            } else {
                let new_hi = *hi.min(limit);
                Some((lo, new_hi))
            }
        })
        .collect();

    if result.is_empty() {
        return result;
    }

    result.sort_by_key(|(lo, hi)| (*lo, *hi));

    let mut merged = Vec::with_capacity(result.len());
    for (lo, hi) in result {
        if let Some((last_lo, last_hi)) = merged.last_mut() {
            if lo <= *last_hi {
                *last_hi = hi.max(*last_hi);
            } else {
                merged.push((lo, hi));
            }
        } else {
            merged.push((lo, hi));
        }
    }

    merged
}
