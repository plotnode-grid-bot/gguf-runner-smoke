pub fn clip_spans(ranges: Vec<(u32, u32)>, limit: u32) -> Vec<(u32, u32)> {
    let mut valid_ranges: Vec<(u32, u32)> = ranges
        .into_iter()
        .filter(|&(lo, hi)| lo <= hi && lo <= limit)
        .map(|(lo, hi)| (lo, hi.min(limit)))
        .collect();

    valid_ranges.sort_by(|&(lo1, _), &(lo2, _)| lo1.cmp(&lo2).then_with(|| hi1.cmp(&hi2)));

    let mut merged_ranges = Vec::new();
    for (lo, hi) in valid_ranges {
        if let Some(&(last_lo, last_hi)) = merged_ranges.last() {
            if lo <= last_hi {
                let new_hi = last_hi.max(hi);
                merged_ranges.pop();
                merged_ranges.push((last_lo, new_hi));
            } else {
                merged_ranges.push((lo, hi));
            }
        } else {
            merged_ranges.push((lo, hi));
        }
    }

    merged_ranges
}
