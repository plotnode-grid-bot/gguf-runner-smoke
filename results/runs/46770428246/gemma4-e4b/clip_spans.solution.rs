pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    if spans.is_empty() {
        return Vec::new();
    }

    // 1. Clip and filter ranges
    let mut clipped_spans: Vec<(u32, u32)> = spans
        .iter()
        .filter_map(|&(lo, hi)| {
            // Drop a range when lo > hi
            if lo > hi {
                return None;
            }
            // Drop a range when lo > limit
            if lo > limit {
                return None;
            }

            // Otherwise, if hi > limit, lower hi to the limit.
            let new_hi = std::cmp::min(hi, limit);

            // Ensure the clipped range is valid after limiting
            if lo <= new_hi {
                Some((lo, new_hi))
            } else {
                None
            }
        })
        .collect();

    if clipped_spans.is_empty() {
        return Vec::new();
    }

    // 2. Sort the ranges by lo, then by hi
    clipped_spans.sort_unstable_by(|a, b| {
        a.0.cmp(&b.0).then(a.1.cmp(&b.1))
    });

    // 3. Merge overlapping ranges
    let mut merged_spans: Vec<(u32, u32)> = Vec::new();
    let mut current_span = clipped_spans[0];

    for i in 1..clipped_spans.len() {
        let next_span = clipped_spans[i];

        // Overlap condition: next_lo <= current_hi
        // (1, 3) and (3, 5) overlap because 3 <= 3.
        if next_span.0 <= current_span.1 {
            // Merge: extend the current span's hi
            current_span.1 = std::cmp::max(current_span.1, next_span.1);
        } else {
            // No overlap, push current span and start a
