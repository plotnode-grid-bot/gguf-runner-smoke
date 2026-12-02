pub fn clip_spans(ranges: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    // 1. Clip ranges based on the limit and drop invalid ranges.
    let mut clipped_ranges: Vec<(u32, u32)> = Vec::new();
    for &(lo, hi) in ranges {
        // Drop a range when lo is greater than the limit.
        if lo > limit {
            continue;
        }

        // Drop a range when lo is greater than hi.
        if lo > hi {
            continue;
        }

        let mut new_hi = hi;

        // Otherwise, if hi is greater than the limit, lower hi to the limit.
        if hi > limit {
            new_hi = limit;
        }

        clipped_ranges.push((lo, new_hi));
    }

    if clipped_ranges.is_empty() {
        return Vec::new();
    }

    // 2. Sort the ranges by lo, then by hi.
    clipped_ranges.sort_by(|a, b| {
        if a.0 != b.0 {
            a.0.cmp(&b.0)
        } else {
            a.1.cmp(&b.1)
        }
    });

    // 3. Merge overlapping ranges.
    let mut merged_ranges: Vec<(u32, u32)> = Vec::new();
    let mut current_merged = clipped_ranges[0];

    for i in 1..clipped_ranges.len() {
        let next = clipped_ranges[i];

        // Overlap means the next lo is less than or equal to the current hi.
        // Merge two ranges only when they overlap, including when they share an endpoint.
        // (1, 3) and (3, 5) become (1, 5).
        if next.0 <= current_merged.1 {
            // Merge: update the current merged range to encompass the next one.
            let merged_hi = current_merged.1.max(next.1);
            current_merged = (current_merged.0, merged_hi);
        } else {
