// Breaks: the window is the last w kept items. This version looks at the first w kept items.
pub fn window_dedupe(items: &[i32], w: usize) -> Vec<i32> {
    let mut kept: Vec<i32> = Vec::new();
    for &item in items {
        let to = kept.len().min(w);
        if kept[..to].contains(&item) {
            continue;
        }
        kept.push(item);
    }
    kept
}
