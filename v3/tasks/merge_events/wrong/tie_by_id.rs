// Breaks: on equal timestamps do not compare the ids. This version orders ties by id.
fn is_sorted(v: &[(u32, u32)]) -> bool {
    v.windows(2).all(|w| w[0].0 <= w[1].0)
}

pub fn merge_events(a: &[(u32, u32)], b: &[(u32, u32)]) -> Option<Vec<(u32, u32)>> {
    if !is_sorted(a) || !is_sorted(b) {
        return None;
    }
    let mut out = Vec::with_capacity(a.len() + b.len());
    let (mut i, mut j) = (0, 0);
    while i < a.len() && j < b.len() {
        if a[i] == b[j] {
            out.push(a[i]);
            i += 1;
            j += 1;
        } else if b[j] < a[i] {
            out.push(b[j]);
            j += 1;
        } else {
            out.push(a[i]);
            i += 1;
        }
    }
    out.extend_from_slice(&a[i..]);
    out.extend_from_slice(&b[j..]);
    Some(out)
}
