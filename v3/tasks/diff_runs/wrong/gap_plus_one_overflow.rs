// Breaks: gap can be usize::MAX. This version adds 1 to it and overflows.
pub fn diff_runs(a: &[u8], b: &[u8], gap: usize) -> Option<Vec<(usize, usize)>> {
    if a.len() != b.len() {
        return None;
    }
    // Each run is (first difference, end of last difference, exclusive).
    let mut runs: Vec<(usize, usize)> = Vec::new();
    for i in 0..a.len() {
        if a[i] == b[i] {
            continue;
        }
        match runs.last_mut() {
            Some(run) if i - run.1 < gap + 1 => run.1 = i + 1,
            _ => runs.push((i, i + 1)),
        }
    }
    Some(runs.into_iter().map(|(start, end)| (start, end - start)).collect())
}
