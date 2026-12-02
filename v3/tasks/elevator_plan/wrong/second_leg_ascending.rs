// Breaks: after turning, floors are visited in the order the elevator meets them. This version sorts the second leg upward.
pub fn elevator_plan(floors: u32, start: u32, up: bool, requests: &[u32]) -> Option<Vec<u32>> {
    if start >= floors {
        return None;
    }
    let mut wanted: Vec<u32> = requests.iter().copied().filter(|&f| f < floors).collect();
    wanted.sort();
    wanted.dedup();
    let mut out = Vec::new();
    if up {
        out.extend(wanted.iter().copied().filter(|&f| f >= start));
        out.extend(wanted.iter().copied().filter(|&f| f < start));
    } else {
        out.extend(wanted.iter().rev().copied().filter(|&f| f <= start));
        out.extend(wanted.iter().copied().filter(|&f| f > start));
    }
    Some(out)
}
