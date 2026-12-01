/// Clip and merge inclusive ranges.
///
/// Takes a list of inclusive ranges `(lo, hi)` and a `limit` (u32).
/// Returns a new list of inclusive ranges after:
///   - dropping ranges where `lo > hi`,
///   - dropping ranges where `lo > limit`,
///   - clipping `hi` to `limit` when `hi > limit`,
///   - sorting remaining ranges by `lo`, then `hi`,
///   - merging overlapping ranges (including touching at endpoints),
///     but not merging ranges that only touch outside (e.g., (1,3) and (4,5) stay separate).
///
/// Example: `clip_spans([(1,3), (4,6)], 10)` → `[(1,3), (4,6)]`.
/// Example: `clip_spans([(1,3), (3,5)], 10)` → `[(1,5)]`.
/// Empty input → empty output.
///
/// All values are `u32`.
///
/// # Arguments
/// * `ranges` – A slice of `(lo, hi)` ranges (inclusive).
/// * `limit` – The upper bound (inclusive) to clip `hi` to.
///
/// # Returns
/// A vector of `(lo, hi)` ranges, merged and sorted as described.
pub fn clip_spans(ranges: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    // Step 1: filter and clip
    let mut clipped: Vec<(u32, u32)> = ranges.iter().filter(|&&(lo, hi)| lo <= hi && lo <= limit).map(|(lo, hi)| {
        if hi > limit {
            (lo, limit)
        } else {
            (lo, hi)
        }
    }).collect();

    // Step 2: sort by lo, then hi
    clipped.sort_by_key(|&(lo, hi)| (lo, hi));

    // Step 3: merge overlapping (including touching at hi == next.lo)
    let mut merged: Vec<(u32, u32)> = Vec::new();
    for &(lo, hi) in &clipped {
        if merged.is_empty()
