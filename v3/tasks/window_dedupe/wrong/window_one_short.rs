// Breaks: the window is w items long. This version looks back w minus one items.
pub fn window_dedupe(items: &[i32], w: usize) -> Vec<i32> {
    let mut kept: Vec<i32> = Vec::new();
    for &item in items {
        let from = kept.len().saturating_sub(w.saturating_sub(1));
        if kept[from..].contains(&item) {
            continue;
        }
        kept.push(item);
    }
    kept
}
