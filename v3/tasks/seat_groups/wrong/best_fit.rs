// Breaks: first fit takes the lowest row that has room. This version takes the row with the least room left.
pub fn seat_groups(rows: usize, width: usize, groups: &[usize]) -> Vec<Option<(usize, usize)>> {
    let mut next_free = vec![0usize; rows];
    let mut out = Vec::new();
    for &size in groups {
        let mut best: Option<usize> = None;
        if size > 0 {
            for row in 0..rows {
                if size <= width - next_free[row] && best.map_or(true, |b| width - next_free[row] < width - next_free[b]) {
                    best = Some(row);
                }
            }
        }
        out.push(best.map(|r| {
            let at = next_free[r];
            next_free[r] = (at + size).saturating_add(1).min(width);
            (r, at)
        }));
    }
    out
}
