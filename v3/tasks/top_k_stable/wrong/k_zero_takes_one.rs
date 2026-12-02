// Breaks: k 0 returns an empty list. This version treats 0 like 1 when the slice is not empty.
pub fn top_k_stable(values: &[i64], k: usize) -> Vec<(usize, i64)> {
    let mut ranked: Vec<(usize, i64)> = values.iter().copied().enumerate().collect();
    // Higher value first; for equal values the smaller index first.
    ranked.sort_by(|x, y| y.1.cmp(&x.1).then(x.0.cmp(&y.0)));
    ranked.truncate(k.max(1));
    ranked.sort_by_key(|p| p.0);
    ranked
}
