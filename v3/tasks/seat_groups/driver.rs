pub type Input = (usize, usize, Vec<usize>);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::seat_groups(i.0, i.1, &i.2))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::seat_groups(i.0, i.1, &i.2))
}

pub fn show(i: &Input) -> String {
    format!("seat_groups({}, {}, {:?})", i.0, i.1, i.2)
}

pub fn public_examples() -> Vec<Input> {
    vec![(2, 5, vec![2, 2, 3, 1]), (1, 3, vec![4, 0, 3])]
}

pub fn edge_cases() -> Vec<Input> {
    let u = usize::MAX;
    vec![
        (0, 5, vec![]),
        (0, 5, vec![1, 2]),
        (3, 0, vec![1, 0]),
        (3, 5, vec![]),
        (1, 1, vec![1]),
        (1, 1, vec![1, 1]),
        (1, 1, vec![0, 1]),
        (1, 2, vec![1, 1]),
        (1, 3, vec![1, 1]),
        (1, 3, vec![1, 1, 1]),
        (1, 4, vec![1, 1, 1]),
        (1, 5, vec![2, 2]),
        (1, 5, vec![2, 1]),
        (1, 6, vec![2, 2]),
        (1, 5, vec![5]),
        (1, 5, vec![5, 1]),
        (1, 5, vec![4, 1]),
        (1, 5, vec![3, 1]),
        (1, 5, vec![3, 2]),
        (1, 5, vec![6]),
        (2, 5, vec![6, 5, 1]),
        (2, 5, vec![5, 5, 5]),
        (2, 5, vec![3, 3, 1, 1, 1]),
        (2, 5, vec![3, 3, 2, 1]),
        (2, 6, vec![3, 3, 3, 1, 1]),
        (3, 4, vec![2, 3, 1, 3, 1, 1, 1]),
        (3, 4, vec![4, 4, 4, 4, 1]),
        (2, 7, vec![3, 4, 2, 2, 1]),
        (2, 7, vec![5, 1, 3, 1, 1]),
        (3, 6, vec![1, 5, 1, 5, 4, 2, 1]),
        (2, 4, vec![2, 2, 2, 2]),
        (2, 4, vec![1, 2, 1, 2, 1]),
        (4, 3, vec![0, 0, 3, 0, 3]),
        (1, u, vec![u]),
        (1, u, vec![u, 1]),
        (1, u, vec![u - 1, 1]),
        (1, u, vec![u - 1, 0]),
        (1, u, vec![1, u]),
        (1, u, vec![1, u - 1]),
        (2, u, vec![u, u, 1]),
        (2, u, vec![u - 1, u - 1, 1]),
        (2, u, vec![u - 2, 1, 1]),
        (1, 5, vec![u]),
        (3, 5, vec![u, 2, u, 2]),
        (50, 2, vec![2; 52]),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let u = usize::MAX;
    let rows = match rng.below(12) {
        0 => 0,
        1 => 50,
        _ => 1 + rng.below(4) as usize,
    };
    let width = match rng.below(14) {
        0 => 0,
        1 => u,
        2 => u - rng.below(3) as usize,
        _ => 1 + rng.below(8) as usize,
    };
    let n = rng.below(10);
    let groups = (0..n)
        .map(|_| match rng.below(14) {
            0 => 0,
            1 => u,
            2 => width.saturating_add(1),
            3 => width,
            4 => width.saturating_sub(1),
            5 => width.saturating_sub(2),
            _ => 1 + rng.below(width.clamp(1, 7) as u64) as usize,
        })
        .collect();
    (rows, width, groups)
}
