// Breaks: with window 0, events at the same time as the last kept one are dropped. This version treats window 0 as no debounce.
pub fn debounce_events(events: &[(u32, u32)], window: u32) -> Vec<usize> {
    let mut last: Vec<(u32, u32)> = Vec::new(); // (key, time of last kept event)
    let mut kept = Vec::new();
    for (i, &(time, key)) in events.iter().enumerate() {
        if key != 0 {
            match last.iter_mut().find(|slot| slot.0 == key) {
                Some(slot) => {
                    if window > 0 && time - slot.1 <= window {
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
