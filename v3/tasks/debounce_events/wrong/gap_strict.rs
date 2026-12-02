// Breaks: a gap of exactly window drops the event. This version keeps it.
pub fn debounce_events(events: &[(u32, u32)], window: u32) -> Vec<usize> {
    let mut last: Vec<(u32, u32)> = Vec::new(); // (key, time of last kept event)
    let mut kept = Vec::new();
    for (i, &(time, key)) in events.iter().enumerate() {
        if key != 0 {
            match last.iter_mut().find(|slot| slot.0 == key) {
                Some(slot) => {
                    if time - slot.1 < window {
                        continue;
                    }
                    slot.1 = time;
                }
                None => last.push((key, time)),
            }
        }
        kept.push(i);
    }
    kept
}
