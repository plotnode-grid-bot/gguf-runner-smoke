pub type Input = (Vec<u32>, u32, u32);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::rate_limiter(&i.0, i.1, i.2))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::rate_limiter(&i.0, i.1, i.2))
}

pub fn show(i: &Input) -> String {
    format!("rate_limiter({:?}, {}, {})", i.0, i.1, i.2)
}

pub fn public_examples() -> Vec<Input> {
    vec![(vec![0, 0, 0, 2, 3, 3], 2, 3), (vec![5, 4], 1, 1)]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u32::MAX;
    vec![
        (vec![], 1, 1),
        (vec![], 0, 1),
        (vec![], 1, 0),
        (vec![1, 2], 0, 1),
        (vec![1, 2], 1, 0),
        (vec![0], 1, 1),
        (vec![0, 0, 0], 2, 5),
        (vec![0, 1, 2, 3, 4, 5], 1, 2),
        (vec![0, 0, 3, 3, 4], 1, 3),
        (vec![0, 4, 5, 6, 7], 2, 3),
        (vec![3, 3, 4, 5, 5], 2, 2),
        (vec![10, 10, 10, 11, 12, 13], 3, 2),
        (vec![0, 1, 100, 100, 100, 100], 2, 10),
        (vec![0, 0, 0, 1, 1, 7, 7, 7], 3, 3),
        (vec![0, 0, 0, 5, 8, 8, 9], 3, 4),
        (vec![2, 2, 2, 2, 9, 9, 9, 9], 2, 3),
        (vec![1, 2, 3, 1], 5, 1),
        (vec![1, 1, 0], 5, 1),
        (vec![0, 2, 1, 5], 5, 1),
        (vec![2, 1], 1, 1),
        (vec![5, 5, 5], 2, 1),
        (vec![m - 1, m, m], 1, 1),
        (vec![0, m, m], 1, m),
        (vec![0, 0, m, m], 1, m),
        (vec![m - 5, m - 5, m - 2, m], 2, 3),
        (vec![0, 0, m / 2, m, m], 2, m / 2 + 1),
        (vec![0, 0, 0, m, m, m], m, 1),
        (vec![m, m, m], m, m),
        (vec![0, 4_000_000_000, 4_000_000_000], 1, 4_000_000_000),
        (vec![1, 1, 1, 2_147_483_648, 4_294_967_295], 1, 2_147_483_648),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let m = u32::MAX;
    let big = rng.chance(1, 5);
    let base: u32 = if big { m - rng.below(40) as u32 } else { rng.below(6) as u32 };
    let capacity = match rng.below(12) {
        0 => 0,
        1 => m,
        2 => 1,
        _ => 1 + rng.below(4) as u32,
    };
    let refill_every = match rng.below(14) {
        0 => 0,
        1 => m,
        2 => 1 + rng.below(1 << 31) as u32,
        _ => 1 + rng.below(5) as u32,
    };
    let n = rng.below(10) as usize;
    let mut times = Vec::new();
    let mut t = base as u64;
    for _ in 0..n {
        let step = match rng.below(8) {
            0 | 1 | 2 => 0,
            3 | 4 => 1,
            5 => refill_every as u64,
            6 => (refill_every as u64).saturating_sub(1),
            _ => rng.below(8),
        };
        t = (t + step).min(m as u64);
        times.push(t as u32);
    }
    if rng.chance(1, 8) && times.len() >= 2 {
        // One inversion: lower a time below its predecessor.
        let k = 1 + rng.below(times.len() as u64 - 1) as usize;
        if times[k - 1] > 0 {
            times[k] = times[k - 1] - 1 - rng.below(2).min(times[k - 1] as u64 - 1) as u32;
        }
    }
    (times, capacity, refill_every)
}
