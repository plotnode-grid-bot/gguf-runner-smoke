// Breaks: sizes reach usize::MAX. This version adds before comparing.
pub fn seat_groups(rows: usize, width: usize, groups: &[usize]) -> Vec<Option<(usize, usize)>> {
    let mut next_free = vec![0usize; rows];
    let mut out = Vec::with_capacity(groups.len());
    for &size in groups {
        let mut seated = None;
        if size > 0 {
            for (row, free) in next_free.iter_mut().enumerate() {
                if *free + size <= width {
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
