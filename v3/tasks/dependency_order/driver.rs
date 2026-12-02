pub type Input = (Vec<u32>, Vec<(u32, u32)>);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::dependency_order(&i.0, &i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::dependency_order(&i.0, &i.1))
}

pub fn show(i: &Input) -> String {
    format!("dependency_order({:?}, {:?})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![
        (vec![3, 1, 2, 4], vec![(3, 1), (2, 4)]),
        (vec![1, 2], vec![(1, 2), (2, 1)]),
    ]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u32::MAX;
    vec![
        (vec![], vec![]),
        (vec![], vec![(1, 2)]),
        (vec![5], vec![]),
        (vec![5], vec![(5, 5)]),
        (vec![5], vec![(5, 6)]),
        (vec![5], vec![(6, 5)]),
        (vec![5, 5, 5], vec![]),
        (vec![5, 5, 3], vec![(5, 3)]),
        (vec![3, 2, 1], vec![]),
        (vec![3, 2, 1], vec![(1, 3)]),
        (vec![3, 2, 1], vec![(1, 2), (2, 3)]),
        (vec![1, 2, 3], vec![(3, 1), (3, 1), (3, 1)]),
        (vec![1, 2, 3], vec![(1, 2), (2, 3), (3, 1)]),
        (vec![1, 2, 3], vec![(1, 2), (2, 2)]),
        (vec![1, 2, 3], vec![(1, 4)]),
        (vec![1, 2, 3], vec![(0, 1)]),
        (vec![1, 2, 3], vec![(1, 2), (2, 1), (9, 9)]),
        (vec![1, 2, 3], vec![(2, 1), (3, 1)]),
        (vec![4, 3, 2, 1], vec![(4, 1), (3, 1), (2, 1)]),
        (vec![1, 2, 3, 4], vec![(1, 4), (4, 3), (3, 2)]),
        (vec![1, 2, 3, 4], vec![(1, 3), (2, 4)]),
        (vec![10, 20, 30, 40], vec![(10, 40), (20, 30)]),
        (vec![6, 5, 4, 3, 2, 1], vec![(6, 1), (5, 2), (4, 3)]),
        (vec![1, 2, 3, 4, 5], vec![(2, 1), (3, 1), (4, 2), (5, 2), (5, 3)]),
        (vec![1, 2, 3, 4, 5], vec![(2, 1), (3, 1), (4, 2), (5, 2), (5, 3), (1, 5)]),
        (vec![0, 1], vec![(0, 1)]),
        (vec![0, 1], vec![(1, 0)]),
        (vec![m, 0], vec![(0, m)]),
        (vec![m, 0], vec![(m, 0)]),
        (vec![m, m - 1, 0], vec![]),
        (vec![m, 0], vec![(m, m)]),
        (vec![2, 1, 3], vec![(1, 3)]),
        (vec![2, 1, 3], vec![(3, 2)]),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let m = u32::MAX;
    let n = rng.below(8) as usize;
    let base: Vec<u32> = if rng.chance(1, 6) {
        (0..n as u32).map(|k| if k % 2 == 0 { k } else { m - k }).collect()
    } else {
        (0..n as u32).collect()
    };
    // Hidden order that edges respect, so the graph is acyclic.
    let mut rank: Vec<u32> = base.clone();
    for i in (1..rank.len()).rev() {
        let j = rng.below(i as u64 + 1) as usize;
        rank.swap(i, j);
    }
    let mut ids = base.clone();
    for i in (1..ids.len()).rev() {
        let j = rng.below(i as u64 + 1) as usize;
        ids.swap(i, j);
    }
    let mut deps = Vec::new();
    if n >= 2 {
        for _ in 0..rng.below(9) {
            let i = rng.below(n as u64) as usize;
            let j = rng.below(n as u64) as usize;
            if i == j {
                continue;
            }
            // rank[x] before rank[y] means x is earlier; (later, earlier)
            let (later, earlier) = if i > j { (rank[i], rank[j]) } else { (rank[j], rank[i]) };
            deps.push((later, earlier));
            if rng.chance(1, 5) {
                deps.push((later, earlier));
            }
        }
    }
    if rng.chance(1, 8) && !ids.is_empty() {
        let dup = *rng.pick(&ids.clone());
        ids.insert(rng.below(ids.len() as u64 + 1) as usize, dup);
    }
    match rng.below(9) {
        0 if !deps.is_empty() => {
            let (a, b) = deps[rng.below(deps.len() as u64) as usize];
            deps.push((b, a));
        }
        1 if !ids.is_empty() => {
            let a = *rng.pick(&ids.clone());
            deps.push((a, a));
        }
        2 => deps.push((m - 3, *ids.first().unwrap_or(&1))),
        3 => deps.push((*ids.first().unwrap_or(&1), 1000 + rng.below(3) as u32)),
        4 if ids.len() >= 3 => {
            let (a, b, c) = (ids[0], ids[1], ids[2]);
            deps.push((a, b));
            deps.push((b, c));
            deps.push((c, a));
        }
        _ => {}
    }
    (ids, deps)
}
