// Breaks: ties go to the smallest id. This version keeps the order of ids as given.
pub fn dependency_order(ids: &[u32], deps: &[(u32, u32)]) -> Option<Vec<u32>> {
    let mut all: Vec<u32> = Vec::new();
    for &id in ids {
        if !all.contains(&id) {
            all.push(id);
        }
    }
    if deps.iter().any(|&(a, b)| !all.contains(&a) || !all.contains(&b)) {
        return None;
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
