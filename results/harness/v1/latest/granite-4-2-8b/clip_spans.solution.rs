pub fn clip_spans(ranges: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut filtered: Vec<(u32, u32)> = Vec::new();

    for &(lo, hi) in ranges {
        if lo > hi || lo > limit {
            continue;
        }
        let hi_clipped = if hi > limit { limit } else { hi };
        filtered.push((lo, hi_clipped));
    }

    if filtered.is_empty() {
        return filtered;
    }

    filtered.sort_unstable_by(|a, b| {
        if a.0 != b.0 {
            a.0.cmp(&b.0)
        } else {
            a.1.cmp(&b.1)
        }
    });

    let mut merged: Vec<(u32, u32)> = Vec::new();
    let mut current = filtered[0];

    for &(lo, hi) in filtered.iter().skip(1) {
        if lo <= current.1 { // overlap or touch at endpoint
            current = (current.0, std::cmp::max(current.1, hi));
        } else {
            merged.push(current);
            current = (lo, hi);
        }
    }
    merged.push(current);

    merged
}
