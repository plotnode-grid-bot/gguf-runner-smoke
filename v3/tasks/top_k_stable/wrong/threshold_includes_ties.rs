// Breaks: choose exactly k elements. This version keeps every element with a value at least the k-th largest value.
pub fn top_k_stable(values: &[i64], k: usize) -> Vec<(usize, i64)> {
    if k == 0 || values.is_empty() {
        return Vec::new();
    }
    let mut sorted: Vec<i64> = values.to_vec();
    sorted.sort_by(|a, b| b.cmp(a));
    let cut = sorted[(k - 1).min(sorted.len() - 1)];
    values.iter().copied().enumerate().filter(|p| p.1 >= cut).collect()
}
