// Breaks: capacity 0 keeps the cache empty. This version treats it as capacity 1.
pub fn lru_trace(capacity: usize, accesses: &[u16]) -> (Vec<u16>, u32) {
    // order[0] is the least recently used key, the last one is the most recent.
    let mut order: Vec<u16> = Vec::new();
    let mut evictions: u32 = 0;
    let capacity = capacity.max(1);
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
