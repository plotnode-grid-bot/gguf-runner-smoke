pub type Input = (usize, Vec<u16>);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::lru_trace(i.0, &i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::lru_trace(i.0, &i.1))
}

pub fn show(i: &Input) -> String {
    format!("lru_trace({}, {:?})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![(2, vec![1, 2, 1, 3]), (3, vec![])]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u16::MAX;
    vec![
        (0, vec![]),
        (0, vec![1]),
        (0, vec![1, 2, 3, 1]),
        (1, vec![]),
        (1, vec![5]),
        (1, vec![5, 5, 5]),
        (1, vec![5, 6, 5]),
        (2, vec![1, 2, 3]),
        (2, vec![1, 2, 2, 3]),
        (2, vec![1, 2, 1, 2, 1]),
        (2, vec![1, 1, 2, 2]),
        (3, vec![1, 2, 3, 1, 4]),
        (3, vec![1, 2, 3, 4, 1]),
        (3, vec![1, 2, 3, 3, 3, 4]),
        (3, vec![7, 8]),
        (4, vec![1, 2, 3, 4, 5, 6]),
        (usize::MAX, vec![1, 2, 3, 2, 1]),
        (2, vec![0, m, 0, 1]),
        (2, vec![m, m, 0]),
        (3, vec![1, 2, 3, 2, 4, 1]),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let capacity = match rng.below(10) {
        0 => 0,
        1 => 1,
        2 => 2 + rng.below(2) as usize,
        3 => 1 + rng.below(8) as usize,
        4 => 40 + rng.below(3) as usize,
        _ => 2 + rng.below(4) as usize,
    };
    let alphabet = match rng.below(4) {
        0 => capacity as u64 + 1,
        1 => capacity as u64 + 2,
        2 => 2 + rng.below(6),
        _ => 1 + rng.below(10),
    }
    .clamp(1, 60);
    let n = match rng.below(8) {
        0 => 0,
        1 => 1,
        _ => rng.below(16) as usize,
    };
    let mut v = Vec::new();
    for _ in 0..n {
        let k = if rng.chance(1, 4) && !v.is_empty() {
            // Reuse a recent key to make hits.
            let back = rng.below(v.len().min(4) as u64) as usize;
            v[v.len() - 1 - back]
        } else {
            rng.below(alphabet) as u16
        };
        v.push(k);
    }
    if rng.chance(1, 12) && !v.is_empty() {
        let at = rng.below(v.len() as u64) as usize;
        v[at] = *rng.pick(&[0u16, u16::MAX]);
    }
    (capacity, v)
}
