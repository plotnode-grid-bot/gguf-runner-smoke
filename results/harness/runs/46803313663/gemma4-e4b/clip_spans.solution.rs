pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    if spans.is_empty() {
        return Vec::new();
    }

    let mut clipped_spans: Vec<(u32, u32)> = spans
        .iter()
        .filter_map(|&(lo, hi)| {
            // Drop a range when lo is greater than hi.
            if lo > hi {
                return None;
            }
            // Drop a range when lo is greater than the limit.
            if lo > limit {
                return None;
            }

            // Otherwise, if hi is greater than the limit, lower hi to the limit.
            let new_hi = std::cmp::min(hi, limit);
            Some((lo, new_hi))
        })
        .collect();

    // Sort the ranges that remain by lo, then by hi.
    clipped_spans.sort_unstable_by(|a, b| {
        a.0.cmp(&b.0).then(a.1.cmp(&b.1))
    });

    // Merge overlapping ranges
    let mut merged: Vec<(u32, u32)> = Vec::new();
    if let Some(first_span) = clipped_spans.get(0) {
        let mut current_lo = first_span.0;
        let mut current_hi = first_span.1;

        for i in 1..clipped_spans.len() {
            let (next_lo, next_hi) = clipped_spans[i];

            // Overlap means the next lo is less than or equal to the current hi.
            // (1, 3) and (3, 5) become (1, 5).
            if next_lo <= current_hi {
                // Merge: extend the current hi
                current_hi = std::cmp::max(current_hi, next_hi);
            } else {
                // No overlap, push the current merged span and start a new one
                merged.push((current_lo, current_hi));
                current_lo = next_lo;
