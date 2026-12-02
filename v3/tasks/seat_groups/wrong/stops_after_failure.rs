// Breaks: a group that is not seated does not stop later groups. This version leaves everyone after it unseated.
pub fn seat_groups(rows: usize, width: usize, groups: &[usize]) -> Vec<Option<(usize, usize)>> {
    let mut next_free = vec![0usize; rows];
    let mut out = Vec::with_capacity(groups.len());
    for &size in groups {
        if out.last() == Some(&None) && size > 0 {
            out.push(None);
            continue;
        }
        let mut seated = None;
        if size > 0 {
            for (row, free) in next_free.iter_mut().enumerate() {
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
