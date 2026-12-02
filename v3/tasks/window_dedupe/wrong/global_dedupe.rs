// Breaks: a value can be kept again once it left the window. This version removes every repeat.
pub fn window_dedupe(items: &[i32], w: usize) -> Vec<i32> {
    let mut kept: Vec<i32> = Vec::new();
    for &item in items {
        let from = kept.len().saturating_sub(w);
        if kept.contains(&item) {
            continue;
        }
        kept.push(item);
    }
    kept
}
