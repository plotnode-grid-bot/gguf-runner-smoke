// Breaks: the window holds the last w kept items. This version looks at the last w input items, removed ones included.
pub fn window_dedupe(items: &[i32], w: usize) -> Vec<i32> {
    let mut kept: Vec<i32> = Vec::new();
    for (i, &item) in items.iter().enumerate() {
        let from = i.saturating_sub(w);
        if items[from..i].contains(&item) {
            continue;
        }
        kept.push(item);
    }
    kept
}
