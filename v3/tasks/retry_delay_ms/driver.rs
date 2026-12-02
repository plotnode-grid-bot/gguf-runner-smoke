pub type Input = (u32, u32, u32);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::retry_delay_ms(i.0, i.1, i.2))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::retry_delay_ms(i.0, i.1, i.2))
}

pub fn show(i: &Input) -> String {
    format!("retry_delay_ms({}, {}, {})", i.0, i.1, i.2)
}

pub fn public_examples() -> Vec<Input> {
    vec![(1, 100, 1000), (5, 100, 1000)]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u32::MAX;
    vec![
        (0, 100, 1000),
        (0, 0, 0),
        (2, 100, 1000),
        (4, 100, 1000),
        (1, 500, 100),
        (3, 0, 10),
        (32, 1, m),
        (32, 3, m),
        (33, 1, m),
        (33, 0, 50),
        (34, 0, 50),
        (40, 3, 50),
        (m, 7, 9),
        (m, 0, 9),
        (31, 1, m),
        (31, 2, m),
        (2, m, m),
        (2, m / 2 + 1, m),
        (2, m / 2, m),
        (1, m, 5),
        (17, 70000, m),
        (1, 0, 0),
        (10, 1, 0),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let m = u32::MAX;
    let attempt = match rng.below(8) {
        0 => 0,
        1 => 1,
        2 | 3 => rng.between(2, 12) as u32,
        4 => rng.between(30, 35) as u32,
        5 => rng.between(13, 29) as u32,
        6 => m - rng.below(2) as u32,
        _ => rng.below(64) as u32,
    };
    let base = match rng.below(7) {
        0 => 0,
        1 => 1,
        2 => rng.between(2, 1000) as u32,
        3 => 1u32 << rng.below(32),
        4 => m - rng.below(3) as u32,
        5 => (m >> rng.below(32)).wrapping_add(rng.below(2) as u32),
        _ => rng.next_u64() as u32,
    };
    let cap = match rng.below(6) {
        0 => m,
        1 => 0,
        2 => rng.below(2000) as u32,
        3 => base.saturating_mul(1 + rng.below(8) as u32),
        4 => rng.next_u64() as u32,
        _ => m - rng.below(3) as u32,
    };
    (attempt, base, cap)
}
