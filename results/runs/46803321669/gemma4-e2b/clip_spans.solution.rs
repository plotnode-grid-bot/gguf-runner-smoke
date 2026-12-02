pub fn clip_spans(ranges: Vec<(u32, u32)>, limit: u32) -> Vec<(u32, u32)> {
    // 1. Initial filtering and clipping
    let mut clipped_ranges: Vec<(u32, u32)> = Vec::new();

    for &(lo, hi) in ranges.iter() {
        // Drop a range when lo is greater than hi. Do not swap the ends.
        if lo <= hi {
            // Drop a range when lo is greater than the limit.
            if lo <= limit {
                // Otherwise, if hi is greater than the limit, lower hi to the limit.
                let new_hi = std::cmp::min(hi, limit);
                clipped_ranges.push((lo, new_hi));
            }
        }
    }

    if clipped_ranges.is_empty() {
        return Vec::new();
    }

    // 2. Sort the ranges by lo, then by hi
    clipped_ranges.sort_by(|a, b| {
        if a.0 != b.0 {
            a.0.cmp(&b.0)
        } else {
            a.1.cmp(&b.1)
        }
    });

    // 3. Merge overlapping ranges
    let mut merged_ranges: Vec<(u32, u32)> = Vec::new();
    let mut current_merged = clipped_ranges[0];

    for i in 1..clipped_ranges.len() {
        let next = clipped_ranges[i];
        let (current_lo, current_hi) = current_merged;
        let (next_lo, next_hi) = next;

        // Overlap means the next lo is less than or equal to the current hi.
        // Merge two ranges only when they overlap, including when they share an endpoint.
        if next_lo <= current_hi {
            // Merge: the new lo is the minimum of the two lo's (which is current_lo due to sorting)
            // and the new hi is the maximum of the two hi's.
            let new_hi = std::cmp::max(current_hi, next_hi);
            current
