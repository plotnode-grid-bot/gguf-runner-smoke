// Breaks: a request must not overlap any accepted request. This version compares with booked and the most recent accepted request only.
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
        let nb = n_booked.min(taken.len());
        let last = if taken.len() > nb { taken.last().copied() } else { None };
        if taken[..nb].iter().chain(last.iter()).any(|&t| overlaps(req, t)) {
            continue;
        }
        taken.push(req);
        accepted.push(index);
    }
    accepted
}
