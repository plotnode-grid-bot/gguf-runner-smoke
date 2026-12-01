pub fn clip_spans(ranges: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut result: Vec<(u32, u32)> = ranges
        .iter()
        .filter_map(|(lo, hi)| {
            if lo > hi {
                return None;
            }
            if lo > limit {
                return None;
            }
            let new_hi = hi.min(limit);
            Some((lo, new_hi))
        })
        .collect();

    if result.is_empty() {
        return result;
    }

    result.sort_by_key(|(lo, hi)| (*lo, *hi));

    let mut merged = Vec::new();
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
