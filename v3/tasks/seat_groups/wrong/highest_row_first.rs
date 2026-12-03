// Breaks: the lowest-numbered row is tried first. This version tries the highest row first.
pub fn seat_groups(rows: usize, width: usize, groups: &[usize]) -> Vec<Option<(usize, usize)>> {
    let mut next_free = vec![0usize; rows];
    let mut out = Vec::with_capacity(groups.len());
    for &size in groups {
        let mut seated = None;
        if size > 0 {
            for (row, free) in next_free.iter_mut().enumerate().rev() {
                if size <= width - *free {
                    seated = Some((row, *free));
                    *free = (*free + size).saturating_add(1).min(width);
                    break;
                }
            }
        }
        out.push(seated);
    }
    out
}
