// Breaks: one seat stays empty after each group. This version seats groups back to back.
pub fn seat_groups(rows: usize, width: usize, groups: &[usize]) -> Vec<Option<(usize, usize)>> {
    let mut next_free = vec![0usize; rows];
    let mut out = Vec::with_capacity(groups.len());
    for &size in groups {
        let mut seated = None;
        if size > 0 {
            for (row, free) in next_free.iter_mut().enumerate() {
                if size <= width - *free {
                    seated = Some((row, *free));
                    *free = (*free + size).min(width);
                    break;
                }
            }
        }
        out.push(seated);
    }
    out
}
