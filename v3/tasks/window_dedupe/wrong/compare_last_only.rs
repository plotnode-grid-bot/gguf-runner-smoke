// Breaks: compare with every item of the window. This version compares only with the last kept item.
pub fn window_dedupe(items: &[i32], w: usize) -> Vec<i32> {
    let mut kept: Vec<i32> = Vec::new();
    for &item in items {
        let from = kept.len().saturating_sub(w);
        if kept[from..].last() == Some(&item) {
            continue;
        }
        kept.push(item);
    }
    kept
}
