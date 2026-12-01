pub fn clip_spans(ranges: Vec<(u32, u32)>, limit: u32) -> Vec<(u32, u32)> {
    // 1. Initial filtering and clipping
    let mut clipped_ranges: Vec<(u32, u32)> = Vec::new();
    for &(lo, hi) in &ranges {
        if lo <= hi {
            let new_lo = lo.min(limit);
            let new_hi = hi.min(limit);

            if new_lo <= new_hi {
                clipped_ranges.push((new_lo, new_hi));
            }
        }
    }

    if clipped_ranges.is_empty() {
        return Vec::new();
    }

    // 2. Sort the ranges
    clipped_ranges.sort_by(|a, b| {
        a.0.cmp(&b.0).then(a.1.cmp(&b.1))
    });

    // 3. Merge overlapping ranges
    let mut merged_ranges: Vec<(u32, u32)> = Vec::new();
    let mut current_merged = clipped_ranges[0];

    for i in 1..clipped_ranges.len() {
        let next = clipped_ranges[i];
        let (current_lo, current_hi) = current_merged;
        let (next_lo, next_hi) = next;

        // Overlap condition: the next lo is less than or equal to the current hi.
        // This handles touching endpoints as merging, e.g., (1, 3) and (3, 5) merge to (1, 5).
        if next_lo <= current_hi {
            // Merge: update the current merged range to encompass both
            let new_hi = current_hi.max(next_hi);
            current_merged = (current_lo, new_hi);
        } else {
            // No overlap, finalize the current merged range and start a new one
            merged_ranges.push(current_merged);
            current_merged = next;
        }
    }

    // Push the last accumulated merged range
    merged_ranges.push(current_merged);
