// Breaks: check every booked interval. This version checks only the first valid booked interval.
fn overlaps(a: (u32, u32), b: (u32, u32)) -> bool {
    a.0 < b.1 && b.0 < a.1
}

pub fn book_slots(booked: &[(u32, u32)], requests: &[(u32, u32)]) -> Vec<usize> {
    let mut taken: Vec<(u32, u32)> = booked.iter().copied().filter(|&(s, e)| s < e).collect();
    let mut accepted = Vec::new();
    for (index, &req) in requests.iter().enumerate() {
        if req.0 >= req.1 {
            continue;
        }
        let n_booked = booked.iter().filter(|&&(s, e)| s < e).count();
        let limit = if n_booked > 0 { taken.len() - n_booked + 1 } else { taken.len() };
        if taken.iter().skip(taken.len() - limit.min(taken.len())).any(|&t| overlaps(req, t)) {
            continue;
        }
        taken.push(req);
        accepted.push(index);
    }
    accepted
}
