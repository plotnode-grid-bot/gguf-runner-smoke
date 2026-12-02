pub type Input = (Vec<(u32, u32)>, Vec<(u32, u32)>);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::merge_events(&i.0, &i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::merge_events(&i.0, &i.1))
}

pub fn show(i: &Input) -> String {
    format!("merge_events({:?}, {:?})", i.0, i.1)
}

fn c(a: &[(u32, u32)], b: &[(u32, u32)]) -> Input {
    (a.to_vec(), b.to_vec())
}

pub fn public_examples() -> Vec<Input> {
    vec![c(&[(1, 9), (3, 1)], &[(1, 2), (2, 7)]), c(&[(5, 1), (4, 1)], &[])]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u32::MAX;
    vec![
        c(&[], &[]),
        c(&[(1, 1)], &[]),
        c(&[], &[(1, 1)]),
        c(&[(1, 1)], &[(1, 1)]),
        c(&[(1, 1)], &[(1, 2)]),
        c(&[(1, 2)], &[(1, 1)]),
        c(&[(1, 5), (1, 3)], &[(1, 4)]),
        c(&[(1, 4)], &[(1, 5), (1, 3)]),
        c(&[(1, 1), (1, 1)], &[(1, 1)]),
        c(&[(1, 1)], &[(1, 1), (1, 1)]),
        c(&[(1, 1), (1, 1)], &[(1, 1), (1, 1)]),
        c(&[(1, 1), (2, 2)], &[(2, 2), (3, 3)]),
        c(&[(2, 2), (2, 1)], &[(2, 1), (2, 2)]),
        c(&[(1, 1), (3, 3)], &[(2, 2), (4, 4)]),
        c(&[(1, 1), (2, 2), (3, 3)], &[(9, 9)]),
        c(&[(9, 9)], &[(1, 1), (2, 2), (3, 3)]),
        c(&[(2, 1), (1, 1)], &[(5, 5)]),
        c(&[(5, 5)], &[(2, 1), (1, 1)]),
        c(&[(2, 1), (1, 1)], &[(1, 1), (2, 1)]),
        c(&[(1, 1), (3, 1), (2, 1)], &[]),
        c(&[(3, 1), (3, 2), (3, 0)], &[(3, 9)]),
        c(&[(0, 0)], &[(m, m)]),
        c(&[(m, 1)], &[(m, 1)]),
        c(&[(m, 2), (m, 1)], &[(m, 1)]),
        c(&[(m, 0), (0, 0)], &[]),
        c(&[(1, 1), (2, 2)], &[(1, 1), (3, 3), (2, 2)]),
        c(&[(1, 7), (2, 7)], &[(1, 7), (2, 8)]),
    ]
}

fn sorted_list(rng: &mut Rng, base: u32, spread: u64) -> Vec<(u32, u32)> {
    let n = match rng.below(6) {
        0 => 0,
        1 => 1,
        _ => rng.below(6) as usize,
    };
    let mut ts = base;
    let mut v = Vec::new();
    for _ in 0..n {
        let step = rng.below(spread);
        ts = ts.saturating_add(step as u32);
        v.push((ts, rng.below(4) as u32));
    }
    v
}

pub fn random_case(rng: &mut Rng) -> Input {
    let (base, spread) = match rng.below(6) {
        0 => (u32::MAX - 6, 3),
        1 => (0, 2),
        _ => (rng.below(3) as u32, 3),
    };
    let mut a = sorted_list(rng, base, spread);
    let mut b = sorted_list(rng, base, spread);
    // Make the lists share events often, so the cancel rule fires.
    if rng.chance(1, 3) && !a.is_empty() {
        let k = rng.below(a.len() as u64) as usize;
        b.push(a[k]);
        b.sort_by_key(|e| e.0);
    }
    // Sometimes break the order in one list, with a small defect.
    if rng.chance(1, 5) {
        let target = if rng.chance(1, 2) { &mut a } else { &mut b };
        if target.len() >= 2 {
            let k = 1 + rng.below(target.len() as u64 - 1) as usize;
            let prev = target[k - 1].0;
            if prev > 0 {
                target[k].0 = prev - 1;
            }
        }
    }
    if rng.chance(1, 8) {
        std::mem::swap(&mut a, &mut b);
    }
    (a, b)
}
