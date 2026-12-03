pub type Input = (Vec<u8>, Vec<u8>, usize);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::diff_runs(&i.0, &i.1, i.2))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::diff_runs(&i.0, &i.1, i.2))
}

pub fn show(i: &Input) -> String {
    format!("diff_runs({:?}, {:?}, {})", i.0, i.1, i.2)
}

pub fn public_examples() -> Vec<Input> {
    vec![
        (vec![1, 2, 3, 4, 5, 6], vec![1, 9, 3, 9, 9, 6], 1),
        (vec![1, 2, 3, 4, 5, 6], vec![1, 9, 3, 9, 9, 6], 0),
        (vec![1, 2], vec![1], 0),
    ]
}

// Build b from a by flipping the listed positions.
fn flip(n: usize, at: &[usize], gap: usize) -> Input {
    let a: Vec<u8> = (0..n).map(|k| (k % 5) as u8).collect();
    let mut b = a.clone();
    for &p in at {
        b[p] = b[p].wrapping_add(1);
    }
    (a, b, gap)
}

pub fn edge_cases() -> Vec<Input> {
    let u = usize::MAX;
    vec![
        (vec![], vec![], 0),
        (vec![], vec![], u),
        (vec![], vec![1], 0),
        (vec![1], vec![], u),
        (vec![1, 2, 3], vec![1, 2], 5),
        (vec![1, 2, 3], vec![1, 2, 3], 0),
        (vec![1, 2, 3], vec![1, 2, 3], u),
        (vec![1], vec![2], 0),
        flip(1, &[0], u),
        flip(5, &[0], 0),
        flip(5, &[4], 0),
        flip(5, &[0, 4], 3),
        flip(5, &[0, 4], 4),
        flip(5, &[0, 1, 2, 3, 4], 0),
        flip(5, &[1, 2], 0),
        flip(5, &[1, 3], 0),
        flip(5, &[1, 3], 1),
        flip(5, &[1, 3], 2),
        flip(8, &[1, 4], 2),
        flip(8, &[1, 4], 3),
        flip(8, &[1, 5], 3),
        flip(8, &[1, 5], 4),
        flip(10, &[1, 3, 5, 7], 1),
        flip(10, &[1, 3, 5, 7], 0),
        flip(10, &[1, 4, 7], 2),
        flip(10, &[1, 4, 7], 1),
        flip(10, &[0, 1, 5, 6, 9], 2),
        flip(10, &[0, 1, 5, 6, 9], 3),
        flip(10, &[0, 1, 5, 6, 9], 4),
        flip(10, &[2, 3, 8], 4),
        flip(10, &[2, 3, 8], 5),
        flip(10, &[2, 3, 8], u),
        flip(10, &[0, 9], u),
        flip(10, &[0, 9], u - 1),
        flip(10, &[0, 4, 9], 4),
        flip(10, &[0, 5, 9], 4),
        flip(10, &[0, 5, 9], 3),
        flip(6, &[2], u),
        flip(6, &[1, 2, 4], 1),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = match rng.below(8) {
        0 => 0,
        _ => rng.below(14) as usize,
    };
    let gap = match rng.below(10) {
        0 => usize::MAX,
        1 => usize::MAX - 1,
        2 => 0,
        _ => rng.below(5) as usize,
    };
    let a: Vec<u8> = (0..n).map(|_| rng.below(3) as u8).collect();
    let mut b = a.clone();
    // Differences come in clusters spaced about gap apart.
    let density = rng.below(4);
    let mut i = 0usize;
    while i < n {
        if rng.below(4) < density.max(1) {
            b[i] = b[i].wrapping_add(1 + rng.below(2) as u8);
            i += 1 + if rng.chance(1, 2) { 0 } else { (gap.min(6) as u64 + rng.below(3)) as usize };
        } else {
            i += 1;
        }
    }
    if rng.chance(1, 10) {
        if rng.chance(1, 2) {
            b.push(0);
        } else {
            b.pop();
        }
    }
    (a, b, gap)
}
