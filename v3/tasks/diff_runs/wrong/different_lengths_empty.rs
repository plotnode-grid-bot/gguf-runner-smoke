// Breaks: slices of different lengths give None. This version gives an empty list.
pub fn diff_runs(a: &[u8], b: &[u8], gap: usize) -> Option<Vec<(usize, usize)>> {
    if a.len() != b.len() {
        return Some(Vec::new());
    }
    // Each run is (first difference, end of last difference, exclusive).
    let mut runs: Vec<(usize, usize)> = Vec::new();
    for i in 0..a.len() {
        if a[i] == b[i] {
            continue;
        }
        match runs.last_mut() {
            Some(run) if i - run.1 <= gap => run.1 = i + 1,
            _ => runs.push((i, i + 1)),
        }
    }
    Some(runs.into_iter().map(|(start, end)| (start, end - start)).collect())
}
