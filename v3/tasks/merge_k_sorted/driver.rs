pub type Input = (Vec<Vec<u32>>, usize);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::merge_k_sorted(&i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::merge_k_sorted(&i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("merge_k_sorted({:?}, {})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![
        (vec![vec![1, 3, 3, 9], vec![2, 3, 10], vec![]], 10),
        (vec![vec![1, 3, 3, 9], vec![2, 3, 10], vec![]], 3),
        (vec![vec![1, 5], vec![4, 2]], 1),
    ]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u32::MAX;
    let u = usize::MAX;
    vec![
        (vec![], 0),
        (vec![], 5),
        (vec![vec![]], 5),
        (vec![vec![], vec![]], u),
        (vec![vec![7]], 0),
        (vec![vec![7]], 1),
        (vec![vec![7, 7, 7]], 5),
        (vec![vec![1, 2, 3]], 2),
        (vec![vec![1, 2, 3]], 3),
        (vec![vec![1, 2, 3]], 4),
        (vec![vec![1, 2], vec![1, 2]], 5),
        (vec![vec![1, 1, 2], vec![1, 3], vec![3, 3]], 4),
        (vec![vec![1, 1, 2], vec![1, 3], vec![3, 3]], 3),
        (vec![vec![0], vec![0], vec![0]], 2),
        (vec![vec![0, 5], vec![5, 9]], 0),
        (vec![vec![3, 1]], 0),
        (vec![vec![3, 1]], u),
        (vec![vec![1, 2, 3, 2]], 1),
        (vec![vec![1, 2, 3, 4], vec![1, 2, 3, 3, 2]], 2),
        (vec![vec![1, 2], vec![3, 4], vec![9, 8]], 1),
        (vec![vec![2, 2, 1]], 1),
        (vec![vec![5, 4, 4]], 2),
        (vec![vec![1, 1, 1, 0]], 3),
        (vec![vec![m]], 1),
        (vec![vec![m], vec![m]], 5),
        (vec![vec![0, m], vec![m, m], vec![1]], u),
        (vec![vec![0, m], vec![m, m], vec![1]], 3),
        (vec![vec![m - 1, m]], 1),
        (vec![vec![m, m - 1]], 1),
        (vec![vec![m, 0]], 2),
        (vec![vec![4, 5, 6], vec![1, 9], vec![2, 3, 7, 8]], u),
        (vec![vec![4, 5, 6], vec![1, 9], vec![2, 3, 7, 8]], 6),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let m = u32::MAX;
    let k = rng.below(5) as usize;
    let high = rng.chance(1, 4);
    let range = if rng.chance(1, 2) { 5 } else { 12 };
    let mut lists: Vec<Vec<u32>> = Vec::new();
    for _ in 0..k {
        let len = match rng.below(6) {
            0 => 0,
            _ => rng.below(6) as usize,
        };
        let mut l: Vec<u32> = (0..len)
            .map(|_| {
                let v = rng.below(range) as u32;
                if high && rng.chance(1, 3) { m - v.min(3) } else { v }
            })
            .collect();
        l.sort();
        lists.push(l);
    }
    let distinct = {
        let mut all: Vec<u32> = lists.iter().flatten().copied().collect();
        all.sort();
        all.dedup();
        all.len()
    };
    let cap = match rng.below(9) {
        0 => 0,
        1 => usize::MAX,
        2 => distinct,
        3 => distinct + 1,
        4 => distinct.saturating_sub(1),
        _ => rng.below(10) as usize,
    };
    if rng.chance(1, 5) {
        // One list becomes unsorted, often near its end so a small cap stops before it.
        let nonempty: Vec<usize> = (0..lists.len()).filter(|&i| lists[i].len() >= 2).collect();
        if !nonempty.is_empty() {
            let li = *rng.pick(&nonempty);
            let l = &mut lists[li];
            match rng.below(3) {
                0 => {
                    let at = l.len() - 2;
                    if l[at] != l[at + 1] {
                        l.swap(at, at + 1);
                    } else {
                        l.push(l[at].saturating_sub(1));
                        if l[l.len() - 1] == l[l.len() - 2] { l.push(0); l.push(m); l.push(0); }
                    }
                }
                1 => {
                    let last = l[l.len() - 1];
                    if last > 0 { l.push(last - 1); } else { l.insert(0, 1); }
                }
                _ => {
                    let first = l[0];
                    if first < m { l.insert(1, first + 1); l.insert(2, first); } else { l.push(0); }
                }
            }
        }
    }
    (lists, cap)
}
