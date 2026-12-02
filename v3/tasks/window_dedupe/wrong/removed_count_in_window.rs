// Breaks: removed items are not part of any window. This version also pushes a removed item into the window.
pub fn window_dedupe(items: &[i32], w: usize) -> Vec<i32> {
    let mut kept: Vec<i32> = Vec::new();
    let mut window: Vec<i32> = Vec::new();
    for &item in items {
        let from = window.len().saturating_sub(w);
        let dup = window[from..].contains(&item);
        window.push(item);
        if !dup {
            kept.push(item);
        }
    }
    kept
}
