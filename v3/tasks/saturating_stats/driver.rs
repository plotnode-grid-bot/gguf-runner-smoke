pub type Input = (Vec<i32>,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::saturating_stats(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::saturating_stats(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("saturating_stats({:?})", i.0)
}

pub fn public_examples() -> Vec<Input> {
    vec![(vec![1, 2, 4],), (vec![-1, -2],), (vec![i32::MAX, i32::MAX],)]
}

pub fn edge_cases() -> Vec<Input> {
    let (lo, hi) = (i32::MIN, i32::MAX);
    vec![
        (vec![],),
        (vec![0],),
        (vec![5],),
        (vec![-5],),
        (vec![hi],),
        (vec![lo],),
        (vec![0, 0],),
        (vec![1, 2],),
        (vec![2, 1],),
        (vec![-1, 1],),
        (vec![-1, 0],),
        (vec![-2, -1],),
        (vec![-3, -4],),
        (vec![-1, -1, -2],),
        (vec![-1, -2, -2],),
        (vec![1, 1, 2],),
        (vec![3, 3, 3],),
        (vec![-3, -3, -3],),
        (vec![-7, 2],),
        (vec![-7, -2, 4],),
        (vec![-10, -20, -30, -41],),
        (vec![10, 20, 30, 41],),
        (vec![5, 5, 5, 6],),
        (vec![-5, -5, -5, -6],),
        (vec![hi, lo],),
        (vec![lo, hi],),
        (vec![lo, lo],),
        (vec![hi, hi, hi],),
        (vec![lo, lo, lo],),
        (vec![lo, lo, lo + 1],),
        (vec![hi, hi, hi - 1],),
        (vec![lo, hi, hi],),
        (vec![lo, lo, hi],),
        (vec![lo, -1],),
        (vec![hi, 1],),
        (vec![lo, 0, 0],),
        (vec![hi, 0, 0],),
        (vec![-1; 7],),
        (vec![hi; 9],),
        (vec![lo; 9],),
        (vec![0, 0, 0, 0, 0, 0, 0, 1],),
        (vec![0, 0, 0, 0, 0, 0, 0, -1],),
        (vec![-1, -2, -3, -4, -5, -6],),
        (vec![-5, -1, -5, -1, -5, -1, -5],),
        (vec![3, -3, 8, -8, 1],),
    ]
}

fn val(rng: &mut Rng) -> i32 {
    match rng.below(8) {
        0 => rng.between_i64(-5, 5) as i32,
        1 => i32::MAX - rng.below(3) as i32,
        2 => i32::MIN + rng.below(3) as i32,
        3 => rng.between_i64(-100, 100) as i32,
        4 => rng.next_u64() as i32,
        5 => (rng.next_u64() as i32) >> rng.below(32),
        6 => -(rng.between(1, 9) as i32),
        _ => rng.between_i64(-1000, 1000) as i32,
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let len = match rng.below(8) {
        0 => 0,
        1 => 1,
        2 => 2,
        3 => rng.between(3, 5) as usize,
        4 => rng.between(1, 9) as usize,
        _ => rng.between(2, 25) as usize,
    };
    let mut v: Vec<i32> = match rng.below(5) {
        0 => (0..len).map(|_| -(rng.between(1, 30) as i32)).collect(),
        1 => {
            let c = val(rng);
            (0..len).map(|_| c).collect()
        }
        2 => (0..len).map(|_| if rng.chance(1, 2) { i32::MAX } else { i32::MIN }).collect(),
        _ => (0..len).map(|_| val(rng)).collect(),
    };
    if !v.is_empty() && rng.chance(1, 4) {
        // One value that differs a little from the rest (near the mean).
        let p = rng.below(v.len() as u64) as usize;
        v[p] = v[p].saturating_add(rng.between_i64(-1, 1) as i32);
    }
    (v,)
}
