pub fn clip_spans(spans: &Vec<(u32, u32)>, limit: u32) -> Vec<(u32, u32)> {
    let mut result: Vec<(u32, u32)> = Vec::new();

    for span in spans.iter() {
        let lo = if span.0 > limit { 0 } else { span.0 };
        let hi = if span.1 > limit { limit } else { span.1 };

        if lo <= hi {
            result.push((lo, hi));
        }
    }

    result.sort_by(|a, b| {
        if a.0 == b.0 {
            a.1.cmp(&b.1)
        } else {
            a.0.cmp(&b.0)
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
