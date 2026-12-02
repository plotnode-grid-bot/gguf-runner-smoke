// Breaks: the elevator sweeps in one direction, then turns once. This version always goes to the nearest unvisited floor.
pub fn elevator_plan(floors: u32, start: u32, up: bool, requests: &[u32]) -> Option<Vec<u32>> {
    if start >= floors {
        return None;
    }
    let mut wanted: Vec<u32> = requests.iter().copied().filter(|&f| f < floors).collect();
    wanted.sort();
    wanted.dedup();
    let mut out = Vec::new();
    let mut at = start;
    while !wanted.is_empty() {
        let k = (0..wanted.len())
            .min_by_key(|&k| (wanted[k].abs_diff(at), if up { wanted[k] < at } else { wanted[k] > at }))
            .unwrap();
        at = wanted.remove(k);
        out.push(at);
    }
    Some(out)
}
