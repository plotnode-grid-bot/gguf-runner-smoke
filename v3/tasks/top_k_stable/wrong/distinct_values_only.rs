// Breaks: equal values are separate elements. This version keeps only the first element of each value.
pub fn top_k_stable(values: &[i64], k: usize) -> Vec<(usize, i64)> {
    let mut ranked: Vec<(usize, i64)> = values.iter().copied().enumerate().collect();
    // Higher value first; for equal values the smaller index first.
    let mut seen = Vec::new();
    ranked.retain(|p| {
        if seen.contains(&p.1) { false } else { seen.push(p.1); true }
    });
    ranked.sort_by(|x, y| y.1.cmp(&x.1).then(x.0.cmp(&y.0)));
    ranked.truncate(k);
    ranked.sort_by_key(|p| p.0);
    ranked
}
