// Breaks: if k is larger than the length, return all elements. This version slices past the end.
pub fn top_k_stable(values: &[i64], k: usize) -> Vec<(usize, i64)> {
    let mut ranked: Vec<(usize, i64)> = values.iter().copied().enumerate().collect();
    // Higher value first; for equal values the smaller index first.
    ranked.sort_by(|x, y| y.1.cmp(&x.1).then(x.0.cmp(&y.0)));
    ranked = ranked[..k].to_vec();
    ranked.sort_by_key(|p| p.0);
    ranked
}
