// Breaks: first fit looks at every row from 0. This version only looks at the row after the last seated one.
pub fn seat_groups(rows: usize, width: usize, groups: &[usize]) -> Vec<Option<(usize, usize)>> {
    let mut next_free = vec![0usize; rows];
    let mut cur = 0usize;
    let mut out = Vec::new();
    for &size in groups {
        let mut seated = None;
        if size > 0 {
            while cur < rows {
                if size <= width - next_free[cur] {
                    seated = Some((cur, next_free[cur]));
                    next_free[cur] = (next_free[cur] + size).saturating_add(1).min(width);
                    break;
                }
                cur += 1;
            }
        }
        out.push(seated);
    }
    out
}
