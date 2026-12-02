// Breaks: values can be i64::MIN. This version sorts by the negated value, which overflows for i64::MIN.
pub fn top_k_stable(values: &[i64], k: usize) -> Vec<(usize, i64)> {
    let mut ranked: Vec<(usize, i64)> = values.iter().copied().enumerate().collect();
    // Higher value first; for equal values the smaller index first.
    ranked.sort_by_key(|p| (-p.1, p.0));
    ranked.truncate(k);
    ranked.sort_by_key(|p| p.0);
    ranked
}
