pub type Input = (Vec<u64>, Vec<(usize, usize, u64)>);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::bank_transfers(&i.0, &i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::bank_transfers(&i.0, &i.1))
}

pub fn show(i: &Input) -> String {
    format!("bank_transfers({:?}, {:?})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![
        (vec![10, 5], vec![(0, 1, 4), (0, 1, 7), (1, 0, 9), (0, 2, 1)]),
        (vec![5, 5], vec![(1, 1, 0)]),
    ]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u64::MAX;
    vec![
        (vec![], vec![]),
        (vec![], vec![(0, 0, 0)]),
        (vec![3], vec![]),
        (vec![3], vec![(0, 0, 1)]),
        (vec![3, 4], vec![(0, 1, 0)]),
        (vec![0, 0], vec![(0, 1, 0)]),
        (vec![0, 0], vec![(0, 1, 1)]),
        (vec![3, 4], vec![(0, 1, 3)]),
        (vec![3, 4], vec![(0, 1, 4)]),
        (vec![3, 4], vec![(0, 2, 1), (2, 0, 1), (5, 6, 0)]),
        (vec![3, 4], vec![(0, 1, 4), (0, 1, 3), (1, 0, 7), (1, 0, 1)]),
        (vec![3, 4], vec![(1, 0, 4), (0, 1, 7), (1, 0, 7)]),
        (vec![5, 0, 0], vec![(0, 1, 5), (1, 2, 5), (2, 0, 5), (0, 2, 1)]),
        (vec![5, 0, 0], vec![(0, 1, 6), (0, 1, 5), (0, 1, 1)]),
        (vec![1, 1, 1], vec![(0, 1, 1), (1, 2, 2), (2, 0, 3), (0, 0, 0), (1, 1, 5)]),
        (vec![m, 0], vec![(0, 1, m), (1, 0, m), (0, 1, 0)]),
        (vec![m, 1], vec![(1, 0, 1)]),
        (vec![m, 0], vec![(1, 0, 0)]),
        (vec![m - 1, 1], vec![(1, 0, 1)]),
        (vec![m - 1, 2], vec![(1, 0, 2), (1, 0, 1), (1, 0, 0)]),
        (vec![m, m], vec![(0, 1, 1), (0, 1, 0)]),
        (vec![m, m, 0], vec![(0, 2, m), (1, 2, 1), (2, 1, m)]),
        (vec![m, 5], vec![(0, 1, m), (1, 0, 5), (1, 0, 6)]),
        (vec![1, 0], vec![(0, 1, 1), (1, 0, 1), (0, 1, 1), (1, 0, 1)]),
        (vec![7], vec![(0, 1, 1), (1, 0, 1), (usize::MAX, 0, 0), (0, usize::MAX, 0)]),
        (vec![7, 7], vec![(usize::MAX, usize::MAX, 0)]),
        (vec![7, 7], vec![(0, 1, m), (1, 0, m)]),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let m = u64::MAX;
    let n = rng.below(5) as usize;
    let mut balances: Vec<u64> = (0..n)
        .map(|_| match rng.below(7) {
            0 => 0,
            1 => m,
            2 => m - rng.below(8),
            _ => rng.below(12),
        })
        .collect();
    if rng.chance(1, 10) {
        balances.clear();
    }
    let k = rng.below(9) as usize;
    let mut bal = balances.clone();
    let mut transfers = Vec::new();
    for _ in 0..k {
        let len = bal.len();
        let from = match rng.below(14) {
            0 => len,
            1 => usize::MAX,
            _ => rng.below(len as u64) as usize,
        };
        let to = match rng.below(14) {
            0 => len,
            1 => usize::MAX - rng.below(2) as usize,
            2 | 3 => from,
            _ => rng.below(len as u64) as usize,
        };
        let have = if from < len { bal[from] } else { 0 };
        let room = if to < len { m - bal[to] } else { 0 };
        let amount = match rng.below(9) {
            0 => 0,
            1 => have,
            2 => have.saturating_add(1),
            3 => room,
            4 => room.saturating_add(1),
            5 => m,
            _ => rng.below(8),
        };
        if from < len && to < len && from != to && amount <= bal[from] && bal[to].checked_add(amount).is_some() {
            bal[from] -= amount;
            bal[to] += amount;
        }
        transfers.push((from, to, amount));
    }
    (balances, transfers)
}
