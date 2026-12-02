pub fn clip_spans(spans: &mut [(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut result: Vec<(u32, u32)> = Vec::new();

    // Sort the spans by lo, then by hi
    spans.sort_by_key(|&(lo, _)| (lo, std::u32::MAX - lo));

    for &(lo, hi) in spans {
        if lo > limit {
            continue;
        }
        if hi > limit {
            hi = limit;
        }

        if let Some(&mut (_, last_hi)) = result.last_mut() {
            if hi < last_hi {
                last_hi = hi;
            }
        } else {
            result.push((lo, hi));
        }
    }

    result
}
