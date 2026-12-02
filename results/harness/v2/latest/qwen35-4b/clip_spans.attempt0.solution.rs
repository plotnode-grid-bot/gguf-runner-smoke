pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut result: Vec<(u32, u32)> = Vec::new();

    for (lo, hi) in spans {
        if *lo > *hi {
            continue;
        }
        if *lo > limit {
            continue;
        }
        let new_hi = *hi.min(limit);
        result.push((*lo, new_hi));
    }

    result.sort();

    let mut merged: Vec<(u32, u32)> = Vec::new();
    for (lo, hi) in result {
        if merged.is_empty() {
            merged.push((lo, hi));
        } else {
            let last = merged.last().unwrap();
            if lo <= last.1 {
                last.1 = hi.max(last.1);
            } else {
                merged.push((lo, hi));
            }
        }
    }

    merged
}
