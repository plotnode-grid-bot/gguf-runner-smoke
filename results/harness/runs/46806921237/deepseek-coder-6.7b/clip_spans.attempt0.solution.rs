pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut clipped_spans: Vec<(u32, u32)> = spans
        .into_iter()
        .filter(|&(lo, hi)| lo <= limit && hi >= lo)
        .map(|(lo, hi)| (lo.max(lo), hi.min(limit)))
        .collect();

    clipped_spans.sort_by_key(|&(lo, _)| lo);
    clipped_spans.sort_by_key(|&(_, hi)| hi);

    let mut merged_spans = Vec::new();
    let mut current_span = clipped_spans.remove(0);

    for next_span in clipped_spans {
        if let (_, current_hi) = current_span;
        let (next_lo, _) = next_span;
        if current_hi >= next_lo {
            current_span.1 = current_span.1.max(next_span.1);
        } else {
            merged_spans.push(current_span);
            current_span = next_span;
        }
    }

    merged_spans.push(current_span);

    merged_spans
}
