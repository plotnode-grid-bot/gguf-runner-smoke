pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut filtered: Vec<(u32, u32)> = spans.iter().filter(|&(lo, hi)| {
        lo <= hi && lo <= limit
    }).map(|(lo, hi)| {
        if hi > limit {
            (lo, limit)
        } else {
            (lo, hi)
        }
    }).collect();

    filtered.sort_unstable_by(|a, b| {
        if a.0 != b.0 {
            a.0.cmp(&b.0)
        } else {
            a.1.cmp(&b.1)
        }
    });

    let mut merged: Vec<(u32, u32)> = Vec::new();
    for span in filtered {
        let (lo, hi) = span;
        if merged.is_empty() {
            merged.push((lo, hi));
            continue;
        }
        let last = &merged.last().unwrap();
        if lo <= last.1 { // overlap or touch at endpoint
            // merge: keep last.lo, take max(last.hi, hi)
            let new_hi = last.1.max(hi);
            merged.pop();
            merged.push((last.0, new_hi));
        } else {
            merged.push((lo, hi));
        }
    }

    merged
}
