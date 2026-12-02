// Breaks: the sorted check also applies when cap is 0. This version returns early for cap 0.
pub fn merge_k_sorted(lists: &[Vec<u32>], cap: usize) -> Option<Vec<u32>> {
    if cap == 0 {
        return Some(Vec::new());
    }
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
    Some(out)
}
