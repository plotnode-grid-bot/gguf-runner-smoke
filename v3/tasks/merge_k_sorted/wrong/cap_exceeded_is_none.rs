// Breaks: a result longer than cap is cut, not rejected. This version returns None.
pub fn merge_k_sorted(lists: &[Vec<u32>], cap: usize) -> Option<Vec<u32>> {
    if lists.iter().any(|l| l.windows(2).any(|p| p[0] > p[1])) {
        return None;
    }
    let mut pos = vec![0usize; lists.len()];
    let mut out: Vec<u32> = Vec::new();
    while out.len() < cap {
        let mut best: Option<u32> = None;
        for (list, &p) in lists.iter().zip(&pos) {
            if p < list.len() && best.map_or(true, |b| list[p] < b) {
                best = Some(list[p]);
            }
        }
        let v = match best {
            Some(v) => v,
            None => break,
        };
        out.push(v);
        for (list, p) in lists.iter().zip(pos.iter_mut()) {
            while *p < list.len() && list[*p] == v {
                *p += 1;
            }
        }
    }
    if out.len() == cap && lists.iter().flatten().any(|&x| !out.contains(&x)) {
        return None;
    }
    Some(out)
}
