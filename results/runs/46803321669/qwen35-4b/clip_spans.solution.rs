pub fn clip_spans<'a>(ranges: impl IntoIterator<Item = &'a (u32, u32)>, limit: u32) -> Vec<(u32, u32)> {
    let mut result: Vec<(u32, u32)> = ranges
        .into_iter()
        .filter_map(|(lo, hi)| {
            if lo > hi {
                None
            } else if lo > limit {
                None
            } else if hi > limit {
                Some((lo, limit))
            } else {
                Some((lo, hi))
            }
        })
        .collect();

    result.sort();

    result.dedup_by_key(|(lo, hi)| lo);

    let mut merged: Vec<(u32, u32)> = Vec::new();
    for (lo, hi) in result {
        if let Some(last) = merged.last_mut() {
            if lo <= last.1 {
                last.1 = hi.max(last.1);
            } else {
                merged.push((lo, hi));
            }
        } else {
            merged.push((lo, hi));
        }
    }

    merged
}
