// Breaks: among equal values the smaller index ranks higher. This version prefers the later index.
pub fn top_k_stable(values: &[i64], k: usize) -> Vec<(usize, i64)> {
    let mut ranked: Vec<(usize, i64)> = values.iter().copied().enumerate().collect();
    // Higher value first; for equal values the smaller index first.
    ranked.sort_by(|x, y| y.1.cmp(&x.1).then(y.0.cmp(&x.0)));
    ranked.truncate(k);
    ranked.sort_by_key(|p| p.0);
    ranked
}
