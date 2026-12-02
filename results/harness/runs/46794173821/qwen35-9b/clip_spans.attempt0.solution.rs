pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut filtered: Vec<(u32, u32)> = spans
        .iter()
        .filter_map(|(lo, hi)| {
            if *lo > *hi {
                None
            } else if *lo > limit {
                None
            } else {
                let new_hi = *hi.min(limit);
                Some((*lo, new_hi))
            }
        })
        .collect();

    filtered.sort_by_key(|(lo, _hi)| (*lo, *_hi));

    let mut result = Vec::new();
    for (lo, hi) in filtered {
        if let Some((last_lo, last_hi)) = result.last_mut() {
            if *lo <= *last_hi {
                *last_hi = hi.max(*last_hi);
            } else {
                result.push((lo, hi));
            }
        } else {
            result.push((lo, hi));
        }
    }

    result
}
