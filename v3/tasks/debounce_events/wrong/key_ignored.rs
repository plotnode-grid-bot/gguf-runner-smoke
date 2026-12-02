// Breaks: keys do not affect each other. This version compares with the last kept event of any key.
pub fn debounce_events(events: &[(u32, u32)], window: u32) -> Vec<usize> {
    let mut last: Option<u32> = None;
    let mut kept = Vec::new();
    for (i, &(time, key)) in events.iter().enumerate() {
        if key != 0 {
            if let Some(l) = last {
                if time - l <= window {
                    continue;
                }
            }
            last = Some(time);
        }
        kept.push(i);
    }
    kept
}
