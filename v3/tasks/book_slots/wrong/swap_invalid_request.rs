// Breaks: an invalid request is rejected. This version swaps its ends and handles it.
fn overlaps(a: (u32, u32), b: (u32, u32)) -> bool {
    a.0 < b.1 && b.0 < a.1
}

pub fn book_slots(booked: &[(u32, u32)], requests: &[(u32, u32)]) -> Vec<usize> {
    let mut taken: Vec<(u32, u32)> = booked.iter().copied().filter(|&(s, e)| s < e).collect();
    let mut accepted = Vec::new();
    for (index, &req) in requests.iter().enumerate() {
        let req = if req.0 > req.1 { (req.1, req.0) } else { req };
        if req.0 >= req.1 {
            continue;
        }
        if taken.iter().any(|&t| overlaps(req, t)) {
            continue;
        }
        taken.push(req);
        accepted.push(index);
    }
    accepted
}
