// Breaks: choose exactly k elements. This version chooses k minus one when k is at least 2 and fewer than the length (a rare slip).
pub fn top_k_stable(values: &[i64], k: usize) -> Vec<(usize, i64)> {
    let mut ranked: Vec<(usize, i64)> = values.iter().copied().enumerate().collect();
    // Higher value first; for equal values the smaller index first.
    ranked.sort_by(|x, y| y.1.cmp(&x.1).then(x.0.cmp(&y.0)));
    let k = if k >= 2 && k < ranked.len() && ranked[k - 1].1 == ranked[k].1 { k - 1 } else { k };
    ranked.truncate(k);
    ranked.sort_by_key(|p| p.0);
    ranked
}
