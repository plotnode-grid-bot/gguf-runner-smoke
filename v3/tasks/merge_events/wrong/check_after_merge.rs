// Breaks: the sort check covers the whole list, not only the part walked. This version checks each list only up to where the walk stops.
fn is_sorted(v: &[(u32, u32)]) -> bool {
    v.windows(2).all(|w| w[0].0 <= w[1].0)
}

pub fn merge_events(a: &[(u32, u32)], b: &[(u32, u32)]) -> Option<Vec<(u32, u32)>> {
    let mut out = Vec::with_capacity(a.len() + b.len());
    let (mut i, mut j) = (0, 0);
    while i < a.len() && j < b.len() {
        if a[i] == b[j] {
            out.push(a[i]);
            i += 1;
            j += 1;
        } else if b[j].0 < a[i].0 {
            out.push(b[j]);
            j += 1;
        } else {
            out.push(a[i]);
            i += 1;
        }
    }
    if !is_sorted(&a[..i]) || !is_sorted(&b[..j]) {
        return None;
    }
    out.extend_from_slice(&a[i..]);
    out.extend_from_slice(&b[j..]);
    Some(out)
}
