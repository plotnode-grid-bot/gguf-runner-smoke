// Breaks: the sorted check covers every element, even beyond the cap. This version checks only the elements it reads.
pub fn merge_k_sorted(lists: &[Vec<u32>], cap: usize) -> Option<Vec<u32>> {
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
                if *p < list.len() && list[*p] < v {
                    return None;
                }
            }
        }
    }
    Some(out)
}
