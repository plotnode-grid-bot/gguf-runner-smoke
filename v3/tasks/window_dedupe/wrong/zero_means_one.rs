// Breaks: w 0 means an empty window, so nothing is removed. This version treats 0 as 1.
pub fn window_dedupe(items: &[i32], w: usize) -> Vec<i32> {
    let mut kept: Vec<i32> = Vec::new();
    for &item in items {
        let from = kept.len().saturating_sub(w.max(1));
        if kept[from..].contains(&item) {
            continue;
        }
        kept.push(item);
    }
    kept
}
