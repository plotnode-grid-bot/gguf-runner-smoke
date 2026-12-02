// Breaks: tie order comes from the merge walk. This version concatenates and sorts by (timestamp, id).
pub fn merge_events(a: &[(u32, u32)], b: &[(u32, u32)]) -> Option<Vec<(u32, u32)>> {
    if !a.windows(2).all(|w| w[0].0 <= w[1].0) || !b.windows(2).all(|w| w[0].0 <= w[1].0) {
        return None;
    }
    let mut out: Vec<(u32, u32)> = a.iter().chain(b.iter()).copied().collect();
    out.sort();
    let mut i = 0;
    let mut ja = 0;
    let _ = (&mut i, &mut ja);
    Some(out)
}
