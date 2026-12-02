// Breaks: do not panic for any w. This version casts w to i32, which goes negative for a huge w and then slices out of range.
pub fn window_dedupe(items: &[i32], w: usize) -> Vec<i32> {
    let mut kept: Vec<i32> = Vec::new();
    for &item in items {
        let from = (kept.len() as i32 - w as i32).max(0) as usize;
        if kept[from..].contains(&item) {
            continue;
        }
        kept.push(item);
    }
    kept
}
