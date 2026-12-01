pub fn clip_spans(spans: &mut Vec<(u32, u32)>, limit: u32) -> Vec<(u32, u32)> {
    // Filter out spans that are out of the limit
    spans.retain(|&(lo, hi)| lo <= limit && hi >= limit);

    // Sort the spans by lo, then by hi
    spans.sort_by_key(|&(lo, _)| lo);
    spans.sort_by_key(|&(_, hi)| hi);

    // Merge overlapping spans
    let mut merged_spans = Vec::new();
    let mut current_span = spans[0];
    for &(lo, hi) in spans.iter() {
        if (lo, hi).cover(&current_span) {
            current_span.1 = hi.max(current_span.1);
        } else {
            merged_spans.push(current_span);
            current_span = (lo, hi);
        }
    }
    merged_spans.push(current_span);

    merged_spans
}
