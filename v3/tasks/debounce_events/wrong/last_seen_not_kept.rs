// Breaks: compare with the last kept event. This version compares with the last event seen for the key, kept or not.
pub fn debounce_events(events: &[(u32, u32)], window: u32) -> Vec<usize> {
    let mut last: Vec<(u32, u32)> = Vec::new(); // (key, time of last kept event)
    let mut kept = Vec::new();
    for (i, &(time, key)) in events.iter().enumerate() {
        if key != 0 {
            match last.iter_mut().find(|slot| slot.0 == key) {
                Some(slot) => {
                    let gap = time - slot.1;
                    slot.1 = time;
                    if gap <= window {
                        continue;
                    }
                }
                None => last.push((key, time)),
            }
        }
        kept.push(i);
    }
    kept
}
