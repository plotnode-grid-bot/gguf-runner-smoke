// Breaks: do not panic for large w. This version subtracts without a check.
pub fn window_dedupe(items: &[i32], w: usize) -> Vec<i32> {
    let mut kept: Vec<i32> = Vec::new();
    for &item in items {
        let from = kept.len() - w.min(usize::MAX);
        if kept[from..].contains(&item) {
            continue;
        }
        kept.push(item);
    }
    kept
}
