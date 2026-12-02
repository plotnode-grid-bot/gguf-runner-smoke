pub type Input = (Vec<i64>, usize);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::top_k_stable(&i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::top_k_stable(&i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("top_k_stable({:?}, {})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![(vec![5, 9, 5, 9, 1], 3), (vec![4, 2], 5)]
}

pub fn edge_cases() -> Vec<Input> {
    let (lo, hi) = (i64::MIN, i64::MAX);
    vec![
        (vec![], 0),
        (vec![], 3),
        (vec![7], 0),
        (vec![7], 1),
        (vec![7], 2),
        (vec![1, 2, 3], 0),
        (vec![1, 2, 3], 1),
        (vec![3, 2, 1], 2),
        (vec![1, 2, 3], 3),
        (vec![1, 2, 3], usize::MAX),
        (vec![2, 2, 2, 2], 2),
        (vec![2, 2, 2, 2], 1),
        (vec![2, 2, 2, 2], 3),
        (vec![1, 3, 3, 3, 2], 2),
        (vec![1, 3, 3, 3, 2], 4),
        (vec![3, 1, 3, 1, 3], 4),
        (vec![5, 9, 5, 5, 9], 4),
        (vec![-1, -2, -1, -3], 2),
        (vec![lo, hi, lo, hi], 3),
        (vec![lo, lo, lo], 2),
        (vec![hi, lo], 1),
        (vec![lo, 0, hi], 2),
        (vec![0, -1, 0, -1], 3),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = match rng.below(10) {
        0 => 0,
        1 => 1,
        _ => rng.below(9) as usize,
    };
    let style = rng.below(4);
    let mut v = Vec::new();
    for _ in 0..n {
        let x = match style {
            0 => rng.below(3) as i64,
            1 => rng.between_i64(-3, 3),
            2 => *rng.pick(&[i64::MIN, i64::MAX, 0, -1, 1, i64::MIN + 1, i64::MAX - 1]),
            _ => {
                if rng.chance(1, 3) && !v.is_empty() {
                    v[rng.below(v.len() as u64) as usize]
                } else {
                    rng.between_i64(-6, 6)
                }
            }
        };
        v.push(x);
    }
    let k = match rng.below(8) {
        0 => 0,
        1 => n,
        2 => n + 1 + rng.below(3) as usize,
        3 => usize::MAX,
        _ => rng.below(n as u64 + 1) as usize,
    };
    (v, k)
}
