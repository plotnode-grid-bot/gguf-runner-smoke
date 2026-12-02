// Breaks: the first event of a key is always kept. This version starts every key at time 0, so an early first event can be dropped.
pub fn debounce_events(events: &[(u32, u32)], window: u32) -> Vec<usize> {
    let mut last = [0u32; 8];
    let mut keys: Vec<u32> = Vec::new();
    let mut kept = Vec::new();
    for (i, &(time, key)) in events.iter().enumerate() {
        if key != 0 {
            let slot = match keys.iter().position(|&k| k == key) {
                Some(p) => p,
                None => {
                    keys.push(key);
                    keys.len() - 1
                }
            };
            if slot >= last.len() { kept.push(i); continue; }
            if time - last[slot] <= window {
                continue;
            }
            last[slot] = time;
        }
        kept.push(i);
    }
    kept
}
