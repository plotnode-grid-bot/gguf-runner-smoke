// Breaks: dependencies come before the task. This version puts the task before what it depends on.
pub fn dependency_order(ids: &[u32], deps: &[(u32, u32)]) -> Option<Vec<u32>> {
    let mut all: Vec<u32> = ids.to_vec();
    all.sort();
    all.dedup();
    if deps.iter().any(|&(a, b)| all.binary_search(&a).is_err() || all.binary_search(&b).is_err()) {
        return None;
    }
    let mut placed: Vec<u32> = Vec::new();
    while placed.len() < all.len() {
        let next = all.iter().copied().find(|id| {
            !placed.contains(id) && deps.iter().filter(|d| d.1 == *id).all(|d| placed.contains(&d.0))
        })?;
        placed.push(next);
    }
    Some(placed)
}
