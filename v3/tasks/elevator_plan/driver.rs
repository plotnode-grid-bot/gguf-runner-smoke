pub type Input = (u32, u32, bool, Vec<u32>);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::elevator_plan(i.0, i.1, i.2, &i.3))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::elevator_plan(i.0, i.1, i.2, &i.3))
}

pub fn show(i: &Input) -> String {
    format!("elevator_plan({}, {}, {}, {:?})", i.0, i.1, i.2, i.3)
}

pub fn public_examples() -> Vec<Input> {
    vec![
        (10, 5, true, vec![7, 2, 5, 9, 2, 12]),
        (10, 5, false, vec![7, 2, 5, 9, 2, 12]),
    ]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u32::MAX;
    vec![
        (0, 0, true, vec![]),
        (0, 0, false, vec![0]),
        (1, 1, true, vec![]),
        (1, 0, true, vec![]),
        (1, 0, true, vec![0]),
        (1, 0, false, vec![0, 0, 1]),
        (5, 5, true, vec![1, 2]),
        (5, 6, false, vec![1, 2]),
        (5, 4, true, vec![4]),
        (5, 4, false, vec![4, 5, 6]),
        (5, 0, true, vec![0, 4, 5, 3]),
        (5, 0, false, vec![0, 4, 5, 3]),
        (5, 4, true, vec![0, 4, 2]),
        (5, 4, false, vec![0, 4, 2]),
        (8, 3, true, vec![3, 3, 3]),
        (8, 3, false, vec![3, 3, 3]),
        (8, 3, true, vec![1, 2]),
        (8, 3, false, vec![1, 2]),
        (8, 3, true, vec![4, 5]),
        (8, 3, false, vec![4, 5]),
        (8, 3, true, vec![2, 4, 3]),
        (8, 3, false, vec![2, 4, 3]),
        (8, 3, true, vec![7, 0, 6, 1, 5, 2, 4]),
        (8, 3, false, vec![7, 0, 6, 1, 5, 2, 4]),
        (8, 3, true, vec![8, 9, 100]),
        (8, 7, true, vec![7, 8, 0]),
        (8, 7, false, vec![7, 8, 0]),
        (10, 9, true, vec![9, 9, 0, 0]),
        (m, m - 1, true, vec![m - 1, m, 0]),
        (m, m - 1, false, vec![m - 1, m, 0, m - 2]),
        (m, m, true, vec![0]),
        (m, 0, false, vec![m - 1, 0, m]),
        (m, 0, true, vec![m - 1, 0, m]),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let m = u32::MAX;
    let floors = match rng.below(10) {
        0 => 0,
        1 => m,
        2 => 1,
        _ => 2 + rng.below(9) as u32,
    };
    let start = match rng.below(12) {
        0 => floors,
        1 => floors.saturating_add(1),
        2 => floors.saturating_sub(1),
        3 => 0,
        _ => rng.below(floors.max(1) as u64) as u32,
    };
    let n = rng.below(9);
    let mut requests = Vec::new();
    for _ in 0..n {
        let f = match rng.below(9) {
            0 => floors,
            1 => floors.saturating_add(rng.below(3) as u32),
            2 => start,
            3 => start.saturating_add(1),
            4 => start.saturating_sub(1),
            5 => {
                if let Some(&p) = requests.last() { p } else { 0 }
            }
            _ => rng.below(floors.min(12).max(1) as u64) as u32,
        };
        requests.push(f);
    }
    (floors, start, rng.chance(1, 2), requests)
}
