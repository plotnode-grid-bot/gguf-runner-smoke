pub type Input = (Vec<(u32, u32)>, Vec<(u32, u32)>);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::book_slots(&i.0, &i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::book_slots(&i.0, &i.1))
}

pub fn show(i: &Input) -> String {
    format!("book_slots({:?}, {:?})", i.0, i.1)
}

fn c(b: &[(u32, u32)], r: &[(u32, u32)]) -> Input {
    (b.to_vec(), r.to_vec())
}

pub fn public_examples() -> Vec<Input> {
    vec![c(&[(0, 4)], &[(4, 6), (5, 8), (6, 8), (3, 5)]), c(&[], &[(3, 3), (7, 2)])]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u32::MAX;
    vec![
        c(&[], &[]),
        c(&[(1, 2)], &[]),
        c(&[], &[(1, 2)]),
        c(&[], &[(5, 5)]),
        c(&[], &[(5, 4)]),
        c(&[(2, 6)], &[(6, 9)]),
        c(&[(2, 6)], &[(0, 2)]),
        c(&[(2, 6)], &[(5, 9)]),
        c(&[(2, 6)], &[(0, 3)]),
        c(&[(2, 6)], &[(3, 4)]),
        c(&[(2, 6)], &[(0, 9)]),
        c(&[(2, 6)], &[(2, 6)]),
        c(&[(2, 6)], &[(4, 4)]),
        c(&[(2, 6)], &[(2, 2), (6, 6), (3, 3)]),
        c(&[(5, 2)], &[(0, 9)]),
        c(&[(5, 2)], &[(3, 4)]),
        c(&[(4, 4)], &[(3, 5)]),
        c(&[(6, 6), (9, 1)], &[(0, 20)]),
        c(&[(0, 3), (2, 5), (8, 9)], &[(5, 8), (3, 5)]),
        c(&[(8, 9), (0, 3)], &[(3, 8)]),
        c(&[], &[(0, 5), (5, 10), (3, 7), (10, 12)]),
        c(&[], &[(0, 5), (3, 7), (5, 10)]),
        c(&[], &[(2, 8), (0, 3), (8, 9), (7, 8)]),
        c(&[], &[(0, 5), (0, 5), (5, 6)]),
        c(&[], &[(4, 9), (5, 5), (4, 9), (1, 2), (2, 4)]),
        c(&[], &[(1, 5), (3, 3), (2, 4), (5, 8)]),
        c(&[], &[(1, 5), (2, 4), (4, 6), (6, 8)]),
        c(&[(m - 1, m)], &[(m - 1, m)]),
        c(&[(m - 1, m)], &[(m, m)]),
        c(&[(0, m)], &[(m - 1, m)]),
        c(&[(0, m)], &[(m, m)]),
        c(&[(m - 5, m)], &[(m - 7, m - 5), (m - 3, m), (m - 1, m)]),
        c(&[], &[(0, m), (m - 1, m), (0, 1)]),
        c(&[], &[(m, 0), (0, m), (3, 3)]),
    ]
}

fn interval(rng: &mut Rng, base: u32, width: u64) -> (u32, u32) {
    let s = base.saturating_add(rng.below(width) as u32);
    match rng.below(10) {
        0 => (s, s),
        1 => (s, s.saturating_sub(1 + rng.below(3) as u32)),
        _ => (s, s.saturating_add(1 + rng.below(4) as u32)),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let (base, width) = match rng.below(6) {
        0 => (u32::MAX - 12, 12),
        1 => (0, 8),
        _ => (rng.below(3) as u32, 14),
    };
    let nb = rng.below(4) as usize;
    let nr = match rng.below(8) {
        0 => 0,
        _ => rng.below(7) as usize,
    };
    let booked = (0..nb).map(|_| interval(rng, base, width)).collect();
    let mut requests: Vec<(u32, u32)> = Vec::new();
    for _ in 0..nr {
        if rng.chance(1, 5) && !requests.is_empty() {
            // Touch or repeat an earlier request.
            let (s, e) = requests[rng.below(requests.len() as u64) as usize];
            let p = match rng.below(3) {
                0 => (e, e.saturating_add(1 + rng.below(3) as u32)),
                1 => (s.saturating_sub(1 + rng.below(3) as u32), s),
                _ => (s, e),
            };
            requests.push(p);
        } else {
            requests.push(interval(rng, base, width));
        }
    }
    (booked, requests)
}
