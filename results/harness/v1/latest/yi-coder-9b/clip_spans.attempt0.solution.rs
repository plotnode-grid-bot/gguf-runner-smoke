pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut spans: Vec<(u32, u32)> = spans.iter()
        .filter_map(|&(lo, hi)| {
            if lo > hi || lo > limit {
                None
            } else if hi > limit {
                Some((lo, limit))
            } else {
                Some((lo, hi))
            }
        })
        .collect();

    spans.sort_by(|a, b| a.0.cmp(&b.0).then(a.1.cmp(&b.1)));

    let mut i = 1;
    while i < spans.len() {
        if spans[i - 1].1 >= spans[i].0 {
            spans[i - 1].1 = spans[i].1.max(spans[i - 1].1);
            spans.remove(i);
        } else {
            i += 1;
        }
    }

    spans
}
