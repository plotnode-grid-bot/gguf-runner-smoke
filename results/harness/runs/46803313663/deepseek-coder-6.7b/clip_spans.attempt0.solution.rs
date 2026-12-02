pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut result: Vec<(u32, u32)> = Vec::new();

    for span in spans {
        let (lo, hi) = *span;
        if lo <= limit && hi >= lo {
            let hi = hi.min(limit);
            result.push((lo, hi));
        }
    }

    result.sort_by_key(|&(lo, _)| lo);
    result.sort_by_key(|&(_, hi)| hi);

    let mut merged = Vec::new();
    for span in result {
        if let Some((_, last_hi)) = merged.last_mut() {
            if span.0 <= last_hi {
                *last_hi = last_hi.max(span.1);
            } else {
                merged.push(span);
            }
        } else {
            merged.push(span);
        }
    }

    merged
}
