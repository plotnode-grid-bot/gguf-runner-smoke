pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    if spans.is_empty() {
        return Vec::new();
    }

    let mut clipped_spans: Vec<(u32, u32)> = spans
        .iter()
        .filter_map(|&(lo, hi)| {
            if lo > hi || lo > limit {
                None
            } else {
                let new_hi = std::cmp::min(hi, limit);
                Some((lo, new_hi))
            }
        })
        .collect();

    if clipped_spans.is_empty() {
        return Vec::new();
    }

    // Sort by lo, then by hi
    clipped_spans.sort_unstable_by(|a, b| {
        a.0.cmp(&b.0).then(a.1.cmp(&b.1))
    });

    merge_ranges(&mut clipped_spans)
}
fn merge_ranges(spans: &mut Vec<(u32, u32)>) -> Vec<(u32, u32)> {
    if spans.is_empty() {
        return Vec::new();
    }

    let mut merged: Vec<(u32, u32)> = Vec::new();
    let mut current_span = spans[0];

    for i in 1..spans.len() {
        let next_span = spans[i];

        // Overlap condition: next_lo <= current_hi
        if next_span.0 <= current_span.1 {
            // Merge: extend the end of the current span
            current_span.1 = std::cmp::max(current_span.1, next_span.1);
        } else {
            // No overlap, push current span and start a new one
            merged.push(current_span);
            current_span = next_span;
        }
    }

    // Push the last processed span
    merged.push(current_span);

    merged
}
