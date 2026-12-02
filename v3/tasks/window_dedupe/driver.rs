pub type Input = (Vec<i32>, usize);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::window_dedupe(&i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::window_dedupe(&i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("window_dedupe({:?}, {})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![(vec![1, 2, 1, 1, 3, 1], 2), (vec![4, 4, 4], 0)]
}

pub fn edge_cases() -> Vec<Input> {
    let (lo, hi) = (i32::MIN, i32::MAX);
    vec![
        (vec![], 0),
        (vec![], 3),
        (vec![5], 0),
        (vec![5], 1),
        (vec![5, 5], 1),
        (vec![5, 5], 0),
        (vec![5, 5, 5, 5], 1),
        (vec![5, 6, 5], 1),
        (vec![5, 6, 5], 2),
        (vec![5, 6, 7, 5], 2),
        (vec![5, 6, 7, 5], 3),
        (vec![1, 2, 1, 1, 3, 1], 1),
        (vec![1, 2, 1, 1, 3, 1], 3),
        (vec![1, 2, 1, 2, 1, 2], 2),
        (vec![1, 2, 1, 2, 1, 2], 1),
        (vec![1, 1, 2, 1, 3, 1, 4, 1], 2),
        (vec![1, 2, 2, 2, 2, 1], 2),
        (vec![1, 2, 2, 2, 2, 1], 1),
        (vec![9, 8, 9, 7, 9, 8], 2),
        (vec![9, 8, 7, 6, 9], 3),
        (vec![9, 8, 7, 6, 9], 4),
        (vec![3, 3, 4, 3, 3, 5, 3], 2),
        (vec![1, 2, 3, 1, 2, 3], 100),
        (vec![1, 2, 3, 1, 2, 3], usize::MAX),
        (vec![1, 2, 3, 1, 2, 3], 0),
        (vec![lo, hi, lo, hi, lo], 1),
        (vec![lo, hi, lo, hi, lo], 2),
        (vec![hi, hi, lo, lo, hi], 2),
        (vec![0, -0, 0], 1),
        (vec![-1, 1, -1, 1], 2),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = match rng.below(8) {
        0 => 0,
        1 => 1,
        _ => rng.below(16) as usize,
    };
    let alphabet = 1 + rng.below(5) as i64;
    let mut v = Vec::new();
    for _ in 0..n {
        let x = match rng.below(10) {
            0 => *rng.pick(&[i32::MIN, i32::MAX]),
            1 if !v.is_empty() => v[v.len() - 1],
            _ => (rng.below(alphabet as u64) as i64 - 1) as i32,
        };
        v.push(x);
    }
    let w = match rng.below(10) {
        0 => 0,
        1 => usize::MAX,
        2 => 20 + rng.below(5) as usize,
        3 => 1,
        _ => 1 + rng.below(5) as usize,
    };
    (v, w)
}
