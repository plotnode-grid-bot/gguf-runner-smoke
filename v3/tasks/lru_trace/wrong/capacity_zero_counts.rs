// Breaks: capacity 0 never evicts, so the count stays 0. This version counts one eviction per access.
pub fn lru_trace(capacity: usize, accesses: &[u16]) -> (Vec<u16>, u32) {
    // order[0] is the least recently used key, the last one is the most recent.
    let mut order: Vec<u16> = Vec::new();
    let mut evictions: u32 = 0;
    if capacity == 0 {
        return (order, accesses.len() as u32);
    }
    for &key in accesses {
        if let Some(pos) = order.iter().position(|&k| k == key) {
            order.remove(pos);
        } else if order.len() == capacity {
            order.remove(0);
            evictions += 1;
        }
        order.push(key);
    }
    order.reverse();
    (order, evictions)
}
