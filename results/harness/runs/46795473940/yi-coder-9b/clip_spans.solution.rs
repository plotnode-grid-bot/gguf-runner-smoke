pub fn clip_spans(spans: &[(u32, u32)], limit: u32) -> Vec<(u32, u32)> {
    let mut result: Vec<(u32, u32)> = Vec::new();

    for span in spans {
        let (lo, hi) = span;
        if *lo > *hi || *lo > limit {
            continue;
        }
        if *hi > limit {
            result.push((*lo, limit));
        } else {
            result.push(span.clone());
        }
    }

    result.sort_by(|a, b| {
        if a.0 < b.0 {
            std::cmp::Ordering::Less
        } else if a.0 > b.0 {
            std::cmp::Ordering::Greater
        } else if a.1 < b.1 {
            std::cmp::Ordering::Less
        } else if a.1 > b.1 {
            std::cmp::Ordering::Greater
        } else {
            std::cmp::Ordering::Equal
        }
    });

    let mut i = 1;
    while i < result.len() {
        if result[i-1].1 >= result[i].0 {
            result[i-1].1 = result[i].1.max(result[i-1].1);
            result.remove(i);
        } else {
            i += 1;
        }
    }

    result
}
