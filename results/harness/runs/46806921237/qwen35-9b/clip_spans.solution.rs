pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut result: Vec<(u32, u32)> = Vec::new();
    
    for (lo, hi) in spans {
        if *lo > *hi {
            continue;
        }
        if *lo > limit {
            continue;
        }
        let new_hi = if *hi > limit { limit } else { *hi };
        result.push((*lo, new_hi));
    }
    
    result.sort_by(|a, b| {
        if a.0 != b.0 {
            a.0.cmp(&b.0)
        } else {
            a.1.cmp(&b.1)
        }
    });
    
    let mut merged: Vec<(u32, u32)> = Vec::new();
    
    for (lo, hi) in result {
        if merged.is_empty() {
            merged.push((lo, hi));
        } else {
            let last = merged.last().unwrap();
            if lo <= last.1 {
                merged.last_mut().unwrap().1 = hi.max(last.1);
            } else {
                merged.push((lo, hi));
            }
        }
    }
    
    merged
}
