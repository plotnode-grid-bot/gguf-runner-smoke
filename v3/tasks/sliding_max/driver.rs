pub type Input = (Vec<i32>, usize);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::sliding_max(&i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::sliding_max(&i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("sliding_max({:?}, {})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![(vec![1, 3, -1, -3, 5, 3, 6, 7], 3), (vec![4, 2, 5], 5), (vec![4, 2, 5], 0)]
}

pub fn edge_cases() -> Vec<Input> {
    let (lo, hi) = (i32::MIN, i32::MAX);
    vec![
        (vec![], 0),
        (vec![], 1),
        (vec![], usize::MAX),
        (vec![5], 0),
        (vec![5], 1),
        (vec![5], 2),
        (vec![-5], 3),
        (vec![lo], 1),
        (vec![lo], 9),
        (vec![lo, lo], 7),
        (vec![hi], usize::MAX),
        (vec![3, 1], 1),
        (vec![3, 1], 2),
        (vec![3, 1], 3),
        (vec![1, 2, 3], 3),
        (vec![1, 2, 3], 4),
        (vec![3, 2, 1], 2),
        (vec![1, 2, 3], 2),
        (vec![-1, -2, -3, -4], 2),
        (vec![-1, -2, -3, -4], 4),
        (vec![-1, -2, -3, -4], 5),
        (vec![-9, -8], 100),
        (vec![0, 0, 0], 2),
        (vec![lo, hi, lo], 2),
        (vec![hi, lo, hi, lo], 3),
        (vec![lo, lo, lo], 2),
        (vec![2, 9, 2, 9, 2], 0),
        (vec![2, 9, 2, 9, 2], usize::MAX),
        (vec![7, 7, 7, 7], 3),
        (vec![5, 4, 3, 2, 1], 3),
        (vec![1, 2, 3, 4, 5], 3),
        (vec![4, 1, 5, 2, 6, 3], 4),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = match rng.below(8) {
        0 => 0,
        1 => 1,
        _ => rng.below(10) as usize,
    };
    let v: Vec<i32> = (0..n)
        .map(|_| match rng.below(10) {
            0 => i32::MIN,
            1 => i32::MAX,
            2 => -(rng.below(6) as i32),
            _ => rng.below(12) as i32 - 6,
        })
        .collect();
    let w = match rng.below(10) {
        0 => 0,
        1 => usize::MAX,
        2 => n,
        3 => n + 1,
        4 => n.saturating_sub(1),
        5 => 1,
        _ => rng.below(n as u64 + 3) as usize,
    };
    (v, w)
}
