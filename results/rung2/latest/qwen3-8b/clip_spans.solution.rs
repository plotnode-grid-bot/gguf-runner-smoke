pub fn clip_spans(spans: Vec<(u32, u32)>, limit: u32) -> Vec<(u32, u32)> {
    spans.into_iter()
        .filter(|&(lo, hi)| lo <= hi && lo <= limit)
        .map(|(lo, hi)| {
            if hi > limit {
                (lo, limit)
            } else {
                (lo, hi)
            }
        })
        .filter(|&(lo, hi)| lo <= hi)
        .collect::<Vec<_>>()
        .into_iter()
        .sorted_by(|a, b| {
            a.0.cmp(&b.0).then_with(|| a.1.cmp(&b.1))
        })
        .fold(Vec::new(), |mut merged, span| {
            if let Some(last) = merged.last_mut() {
                if span.0 <= last.1 {
                    last.1 = last.1.max(span.1);
                } else {
                    merged.push(span);
                }
            } else {
                merged.push(span);
            }
            merged
        })
}
