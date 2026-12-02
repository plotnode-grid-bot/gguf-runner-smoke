// Breaks: the first event of a burst is kept. This version moves the kept event to the latest one in the burst by updating the time of dropped events only when kept.
pub fn debounce_events(events: &[(u32, u32)], window: u32) -> Vec<usize> {
    let mut kept: Vec<usize> = Vec::new();
    let mut last: Vec<(u32, usize)> = Vec::new();
    for (i, &(time, key)) in events.iter().enumerate() {
        if key != 0 {
            if let Some(slot) = last.iter_mut().find(|s| events[s.1].1 == key) {
                if time - events[slot.1].0 <= window {
                    kept.retain(|&k| k != slot.1);
                    slot.1 = i;
                    kept.push(i);
                    continue;
                }
                slot.1 = i;
            } else {
                last.push((time, i));
            }
        }
        kept.push(i);
    }
    kept
}
