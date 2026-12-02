// Breaks: remove only the later copy. This version removes the first copy when a repeat appears (rare slip on repeats).
pub fn window_dedupe(items: &[i32], w: usize) -> Vec<i32> {
    let mut kept: Vec<i32> = Vec::new();
    for &item in items {
        let from = kept.len().saturating_sub(w);
        if kept[from..].contains(&item) {
            continue;
        }
        if let Some(p) = kept.iter().rposition(|&k| k == item) {
            if kept.len() - p > w {
                kept.remove(p);
            }
        }
        kept.push(item);
    }
    kept
}
