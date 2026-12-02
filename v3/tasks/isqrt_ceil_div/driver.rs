pub type Input = (u64, u64);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::isqrt_ceil_div(i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::isqrt_ceil_div(i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("isqrt_ceil_div({}, {})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![(17, 5), (16, 5)]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u64::MAX;
    let k = u32::MAX as u64;
    vec![
        (0, 0),
        (0, 1),
        (0, 7),
        (1, 0),
        (m, 0),
        (1, 1),
        (1, 2),
        (2, 1),
        (3, 1),
        (3, 2),
        (4, 1),
        (4, 2),
        (4, 3),
        (4, 4),
        (4, 5),
        (8, 3),
        (9, 3),
        (9, 4),
        (10, 3),
        (15, 4),
        (16, 4),
        (16, 1),
        (24, 5),
        (25, 5),
        (26, 5),
        (m, 1),
        (m, 2),
        (m, m),
        (m, m - 1),
        (m - 1, m),
        (m, k),
        (m, k + 1),
        (k * k, 1),
        (k * k, k),
        (k * k, k + 1),
        (k * k, m),
        (k * k - 1, 1),
        (k * k - 1, k),
        (k * k + 1, 1),
        (k * k + 1, k),
        (k * k + 2 * k, 1),
        ((1 << 32) - 2, 3),
        (1 << 63, 1),
        (1 << 63, 2),
        ((1 << 62) - 1, 1),
        (1 << 62, 1),
        (1 << 62, 1 << 31),
        (1 << 62, (1 << 31) + 1),
        ((1 << 53) + 1, 1),
        (9_007_199_254_740_993, 2),
        (4_503_599_761_588_224, 67_108_864),
        (4_503_599_761_588_223, 67_108_864),
    ]
}

fn dval(rng: &mut Rng, n: u64) -> u64 {
    match rng.below(9) {
        0 => 0,
        1 => 1,
        2 => 2,
        3 => rng.between(1, 12),
        4 => u64::MAX - rng.below(3),
        5 => n.saturating_add(rng.below(3)).saturating_sub(rng.below(3)),
        6 => (n as f64).sqrt() as u64 + rng.below(3),
        7 => rng.next_u64() >> rng.below(64),
        _ => rng.between(1, 1 << 16),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = match rng.below(9) {
        0 => rng.below(40),
        1 => {
            let k = rng.between(0, 20);
            k * k
        }
        2 => {
            // Perfect squares, including the biggest ones.
            let k = if rng.chance(1, 2) { u32::MAX as u64 - rng.below(4) } else { rng.next_u64() >> 32 };
            k * k
        }
        3 => {
            // One below a big perfect square (a float root rounds it up).
            let k = rng.between(1 << 26, u32::MAX as u64);
            k * k - 1
        }
        4 => {
            let k = rng.between(1 << 26, u32::MAX as u64 - 1);
            k * k + rng.below(3) + if rng.chance(1, 3) { 2 * k - 2 } else { 0 }
        }
        5 => u64::MAX - rng.below(4),
        6 => 1u64 << rng.between(0, 63),
        7 => rng.next_u64(),
        _ => rng.next_u64() >> rng.below(64),
    };
    (n, dval(rng, n))
}
