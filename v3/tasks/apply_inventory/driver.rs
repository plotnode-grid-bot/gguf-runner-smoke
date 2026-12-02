pub type Input = (Vec<u32>, Vec<(usize, i32)>);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::apply_inventory(&i.0, &i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::apply_inventory(&i.0, &i.1))
}

pub fn show(i: &Input) -> String {
    format!("apply_inventory({:?}, {:?})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![(vec![5, 0], vec![(0, -2), (1, 4), (0, 1)]), (vec![1], vec![(0, -2), (0, 5)])]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u32::MAX;
    vec![
        (vec![], vec![]),
        (vec![3, 4], vec![]),
        (vec![], vec![(0, 0)]),
        (vec![], vec![(0, 1)]),
        (vec![1], vec![(1, 1)]),
        (vec![1], vec![(usize::MAX, 0)]),
        (vec![1, 2], vec![(0, 1), (2, 1)]),
        (vec![0], vec![(0, 0)]),
        (vec![0], vec![(0, -1)]),
        (vec![1], vec![(0, -1)]),
        (vec![1], vec![(0, -2)]),
        (vec![1], vec![(0, -1), (0, 1)]),
        (vec![1], vec![(0, -3), (0, 5)]),
        (vec![1], vec![(0, -1), (0, -1)]),
        (vec![2, 2], vec![(0, -2), (1, -1), (0, 3)]),
        (vec![0, 0], vec![(1, 5), (0, 1), (1, -5)]),
        (vec![m], vec![(0, 0)]),
        (vec![m], vec![(0, 1)]),
        (vec![m - 1], vec![(0, 1)]),
        (vec![m - 1], vec![(0, 2)]),
        (vec![m], vec![(0, -1), (0, 1)]),
        (vec![m], vec![(0, 1), (0, -1)]),
        (vec![m, 0], vec![(1, i32::MAX), (1, i32::MAX), (1, i32::MAX)]),
        (vec![0], vec![(0, i32::MAX), (0, i32::MAX), (0, 2)]),
        (vec![0], vec![(0, i32::MAX), (0, i32::MAX), (0, 1)]),
        (vec![m], vec![(0, i32::MIN)]),
        (vec![i32::MAX as u32 + 1], vec![(0, i32::MIN)]),
        (vec![i32::MAX as u32 + 1], vec![(0, i32::MIN), (0, -1)]),
        (vec![m], vec![(0, i32::MIN), (0, i32::MIN)]),
        (vec![5], vec![(0, i32::MIN)]),
        (vec![m, 7], vec![(1, -7), (0, -1), (1, 3)]),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n_items = match rng.below(8) {
        0 => 0,
        _ => 1 + rng.below(3) as usize,
    };
    let m = u32::MAX;
    let mut stock: Vec<u32> = (0..n_items)
        .map(|_| match rng.below(6) {
            0 => 0,
            1 => m,
            2 => m - rng.below(4) as u32,
            3 => 1 + rng.below(5) as u32,
            4 => i32::MAX as u32 + rng.below(3) as u32,
            _ => rng.below(8) as u32,
        })
        .collect();
    let n_ops = rng.below(6) as usize;
    let defect_at = if rng.chance(1, 2) && n_ops > 0 { Some(rng.below(n_ops as u64) as usize) } else { None };
    let mut sim: Vec<i64> = stock.iter().map(|&x| i64::from(x)).collect();
    let mut ops = Vec::new();
    for k in 0..n_ops {
        if n_items == 0 {
            ops.push((rng.below(2) as usize, rng.between_i64(-2, 2) as i32));
            continue;
        }
        let item = rng.below(n_items as u64) as usize;
        let cur = sim[item];
        // A valid change that lands inside 0..=u32::MAX, aimed at the limits.
        let lo = -cur;
        let hi = m as i64 - cur;
        let valid = match rng.below(6) {
            0 => 0,
            1 => lo.max(i32::MIN as i64),
            2 => hi.min(i32::MAX as i64),
            3 => (lo + rng.below(3) as i64).min(hi),
            4 => (hi - rng.below(3) as i64).max(lo),
            _ => rng.between_i64(-3, 3).clamp(lo, hi),
        }
        .clamp(i32::MIN as i64, i32::MAX as i64);
        let valid = valid.clamp(lo, hi);
        let mut change = valid;
        let mut bad_item = item;
        if defect_at == Some(k) {
            match rng.below(3) {
                0 => change = (lo - 1 - rng.below(2) as i64).max(i32::MIN as i64),
                1 => change = (hi + 1 + rng.below(2) as i64).min(i32::MAX as i64),
                _ => bad_item = n_items + rng.below(2) as usize,
            }
        }
        if bad_item < n_items && change >= lo && change <= hi {
            sim[bad_item] += change;
        } else if bad_item < n_items {
            // The step fails; later steps keep the old state so repairs are possible.
        }
        ops.push((bad_item, change as i32));
    }
    // Sometimes make a dip that a later step repairs.
    if n_items > 0 && rng.chance(1, 6) {
        let item = rng.below(n_items as u64) as usize;
        let down = -(stock[item] as i64) - 1;
        if down >= i32::MIN as i64 {
            ops.insert(0, (item, down as i32));
            ops.insert(1, (item, (-down) as i32));
        }
    }
    if rng.chance(1, 10) && !stock.is_empty() {
        stock[0] = m;
    }
    (stock, ops)
}
