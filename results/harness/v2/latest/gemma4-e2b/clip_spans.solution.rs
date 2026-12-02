fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut processed_spans: Vec<(u32, u32)> = Vec::new();

    // 1. Process and clip initial spans
    for &(lo, hi) in spans {
        // Drop a range when lo is greater than hi. Do not swap the ends.
        if lo <= hi {
            let mut current_lo = lo;
            let mut current_hi = hi;

            // Drop a range when lo is greater than the limit.
            if current_lo > limit {
                continue;
            }

            // Otherwise, if hi is greater than the limit, lower hi to the limit.
            if current_hi > limit {
                current_hi = limit;
            }

            processed_spans.push((current_lo, current_hi));
        }
    }

    if processed_spans.is_empty() {
        return Vec::new();
    }

    // 2. Sort the ranges by lo, then by hi.
    processed_spans.sort_by(|a, b| {
        if a.0 != b.0 {
            a.0.cmp(&b.0)
        } else {
            a.1.cmp(&b.1)
        }
    });

    let mut merged_spans: Vec<(u32, u32)> = Vec::new();
    let mut current_merged = processed_spans[0];

    for i in 1..processed_spans.len() {
        let next_span = processed_spans[i];
        let (current_lo, current_hi) = current_merged;
        let (next_lo, next_hi) = next_span;

        // Merge two ranges only when they overlap, including when they share an endpoint.
        // Overlap means the next lo is less than or equal to the current hi.
        if next_lo <= current_hi {
            // Merge: the new lo is the minimum of the current lo and the next lo (which is current_lo due to sorting)
            // and the new hi
