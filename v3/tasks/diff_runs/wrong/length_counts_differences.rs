// Breaks: the length counts every position from the first to the last difference. This version counts only differing positions.
pub fn diff_runs(a: &[u8], b: &[u8], gap: usize) -> Option<Vec<(usize, usize)>> {
    if a.len() != b.len() {
        return None;
    }
    let mut runs: Vec<(usize, usize, usize)> = Vec::new();
    for i in 0..a.len() {
        if a[i] == b[i] {
            continue;
        }
        match runs.last_mut() {
            Some(run) if i - run.1 <= gap => {
                run.1 = i + 1;
                run.2 += 1;
            }
            _ => runs.push((i, i + 1, 1)),
        }
    }
    Some(runs.into_iter().map(|(s, _, n)| (s, n)).collect())
}
