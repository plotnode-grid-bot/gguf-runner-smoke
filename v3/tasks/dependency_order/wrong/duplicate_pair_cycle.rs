// Breaks: a repeated pair changes nothing. This version treats a repeated pair as a cycle.
pub fn dependency_order(ids: &[u32], deps: &[(u32, u32)]) -> Option<Vec<u32>> {
    let mut all: Vec<u32> = ids.to_vec();
    all.sort();
    all.dedup();
    if deps.iter().any(|&(a, b)| all.binary_search(&a).is_err() || all.binary_search(&b).is_err()) {
        return None;
    }
    for (i, d) in deps.iter().enumerate() {
        if deps[..i].contains(d) {
            return None;
        }
    }
    let mut placed: Vec<u32> = Vec::new();
    while placed.len() < all.len() {
        let next = all.iter().copied().find(|id| {
            !placed.contains(id) && deps.iter().filter(|d| d.0 == *id).all(|d| placed.contains(&d.1))
        })?;
        placed.push(next);
    }
    Some(placed)
}
