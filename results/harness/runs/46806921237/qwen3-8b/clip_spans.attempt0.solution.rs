pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut clipped = Vec::new();
    
    for &(lo, hi) in spans {
        if lo > hi {
            continue;
        }
        if lo > limit {
            continue;
        }
        let hi = std::cmp::min(hi, limit);
        clipped.push((lo, hi));
    }
    
    clipped.sort_by(|a, b| {
        if a.0 != b.0 {
            a.0.cmp(&b.0)
        } else {
            a.1.cmp(&b.1)
        }
    });
    
    let mut merged = Vec::new();
    for &(lo, hi) in &clipped {
        if merged.is_empty() {
            merged.push((lo, hi));
        } else {
            let last = merged.last().unwrap();
            if last.1 >= lo {
                let new_lo = last.0;
                let new_hi = std::cmp::max(last.1, hi);
                merged.pop();
                merged.push((new_lo, new_hi));
            } else {
                merged.push((lo, hi));
            }
        }
    }
    
    merged
}
