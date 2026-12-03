// Breaks: a repeated id is one task. This version places it once per repeat.
pub fn dependency_order(ids: &[u32], deps: &[(u32, u32)]) -> Option<Vec<u32>> {
    let mut all: Vec<u32> = ids.to_vec();
    all.sort();
    if deps.iter().any(|&(a, b)| all.binary_search(&a).is_err() || all.binary_search(&b).is_err()) {
        return None;
    }
    let mut placed: Vec<u32> = Vec::new();
    while placed.len() < all.len() {
        let next = all.iter().copied().find(|id| {
            placed.iter().filter(|p| *p == id).count() < all.iter().filter(|a| *a == id).count() && deps.iter().filter(|d| d.0 == *id).all(|d| placed.contains(&d.1))
        })?;
        placed.push(next);
    }
    Some(placed)
}
