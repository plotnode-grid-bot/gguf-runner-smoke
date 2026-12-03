pub type Input = (Vec<(u32, u32)>, u32);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::debounce_events(&i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::debounce_events(&i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("debounce_events({:?}, {})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![
        (vec![(0, 1), (5, 1), (10, 1), (12, 2), (30, 1)], 5),
        (vec![(7, 0), (7, 0), (7, 3), (7, 3)], 100),
    ]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u32::MAX;
    vec![
        (vec![], 0),
        (vec![], 5),
        (vec![(0, 1)], 0),
        (vec![(0, 1), (0, 1)], 0),
        (vec![(0, 1), (1, 1)], 0),
        (vec![(0, 1), (1, 1)], 1),
        (vec![(0, 1), (2, 1)], 1),
        (vec![(3, 1), (3, 2), (3, 1), (3, 2)], 0),
        (vec![(0, 1), (3, 1), (6, 1), (9, 1)], 3),
        (vec![(0, 1), (2, 1), (4, 1), (6, 1)], 3),
        (vec![(0, 1), (2, 1), (4, 1), (6, 1), (8, 1)], 2),
        (vec![(0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1)], 2),
        (vec![(0, 1), (1, 2), (2, 1), (3, 2), (4, 1), (5, 2)], 2),
        (vec![(0, 1), (0, 2), (0, 3)], 10),
        (vec![(0, 0), (0, 0), (1, 0)], 10),
        (vec![(0, 0), (1, 5), (2, 0), (3, 5)], 1),
        (vec![(0, 0), (1, 0), (2, 7), (3, 0), (4, 7)], 1),
        (vec![(1, 4), (50, 9), (51, 4), (52, 9), (100, 4)], 49),
        (vec![(0, 1), (10, 1)], 0),
        (vec![(5, 2), (6, 2), (7, 3), (8, 2), (9, 3)], 1),
        (vec![(0, m), (1, m), (2, m)], 1),
        (vec![(0, 1), (m, 1)], m - 1),
        (vec![(0, 1), (m, 1)], m),
        (vec![(m, 1), (m, 1)], m),
        (vec![(m - 1, 1), (m, 1)], 0),
        (vec![(m - 1, 1), (m, 1)], 1),
        (vec![(0, 1), (m, 2), (m, 1), (m, 2)], m),
        (vec![(m, 5), (m, 5), (m, 6)], 0),
        (vec![(2, 1), (4_000_000_000, 1), (4_000_000_001, 1)], 3_000_000_000),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let m = u32::MAX;
    let n = rng.below(11) as usize;
    let near_max = rng.chance(1, 6);
    let window = match rng.below(10) {
        0 => 0,
        1 => m,
        2 => m - rng.below(3) as u32,
        _ => rng.below(7) as u32,
    };
    let mut t: u64 = if near_max { m as u64 - rng.below(12) } else { rng.below(4) };
    let mut events = Vec::new();
    for _ in 0..n {
        let step = match rng.below(9) {
            0 | 1 => 0,
            2 => window as u64,
            3 => window as u64 + 1,
            4 => (window as u64).saturating_sub(1),
            _ => rng.below(4),
        };
        t = (t + step).min(m as u64);
        let key = match rng.below(8) {
            0 | 1 => 0,
            2 => m,
            _ => 1 + rng.below(3) as u32,
        };
        events.push((t as u32, key));
    }
    (events, window)
}
