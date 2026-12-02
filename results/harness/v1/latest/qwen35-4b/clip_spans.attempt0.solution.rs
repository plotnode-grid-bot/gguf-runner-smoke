pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut result: Vec<(u32, u32)> = Vec::new();

    for (lo, hi) in spans {
        // Drop if lo > hi
        if *lo > *hi {
            continue;
        }

        // Drop if lo > limit
        if *lo > limit {
            continue;
        }

        // Clip hi to limit
        let clipped_hi = *hi.min(limit);
        result.push((*lo, clipped_hi));
    }

    // Sort by lo, then by hi
    result.sort_by(|a, b| {
        if a.0 != b.0 {
            a.0.cmp(&b.0)
        } else {
            a.1.cmp(&b.1)
        }
    });

    // Merge overlapping ranges
    let mut merged: Vec<(u32, u32)> = Vec::new();
    for (lo, hi) in result {
        if let Some(last) = merged.last_mut() {
            // Overlap if next lo <= current hi
            if lo <= last.1 {
                // Merge by extending the end
                last.1 = last.1.max(hi);
            } else {
                merged.push((lo, hi));
            }
        } else {
            merged.push((lo, hi));
        }
    }

    merged
}
