// Breaks: the smallest ready id goes first after every placement. This version builds a depth-first order.
pub fn dependency_order(ids: &[u32], deps: &[(u32, u32)]) -> Option<Vec<u32>> {
    let mut all: Vec<u32> = ids.to_vec();
    all.sort();
    all.dedup();
    if deps.iter().any(|&(a, b)| all.binary_search(&a).is_err() || all.binary_search(&b).is_err()) {
        return None;
    }
    let mut placed: Vec<u32> = Vec::new();
    for &id in &all {
        let mut stack = vec![(id, 0usize)];
        let mut open: Vec<u32> = vec![id];
        while let Some((cur, _)) = stack.pop() {
            if placed.contains(&cur) {
                continue;
            }
            let mut ds: Vec<u32> = deps.iter().filter(|d| d.0 == cur).map(|d| d.1).filter(|d| !placed.contains(d)).collect();
            ds.sort();
            ds.dedup();
            if ds.is_empty() {
                placed.push(cur);
                open.retain(|&o| o != cur);
            } else {
                if ds.iter().any(|d| open.contains(d)) {
                    return None;
                }
                stack.push((cur, 0));
                for d in ds.iter().rev() {
                    open.push(*d);
                    stack.push((*d, 0));
                }
            }
        }
    }
    Some(placed)
}
