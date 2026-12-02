// Breaks: a cycle gives None. This version returns the tasks it could place.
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
            !placed.contains(id) && deps.iter().filter(|d| d.0 == *id).all(|d| placed.contains(&d.1))
        });
        match next {
            Some(n) => placed.push(n),
            None => break,
        }
    }
    Some(placed)
}
