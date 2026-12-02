// Breaks: a hit on a full cache evicts nothing. This version evicts first when the cache is full, then looks for the key.
pub fn lru_trace(capacity: usize, accesses: &[u16]) -> (Vec<u16>, u32) {
    let mut order: Vec<u16> = Vec::new();
    let mut evictions: u32 = 0;
    if capacity == 0 {
        return (order, 0);
    }
    for &key in accesses {
        if order.len() == capacity {
            order.remove(0);
            evictions += 1;
        }
        if let Some(pos) = order.iter().position(|&k| k == key) {
            order.remove(pos);
        }
        order.push(key);
    }
    order.reverse();
    (order, evictions)
}
