pub type Input = (u64, u32);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::digit_sum_base(i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::digit_sum_base(i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("digit_sum_base({}, {})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![(9875, 10), (7, 2), (10, 10)]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u64::MAX;
    vec![
        (0, 0),
        (0, 1),
        (5, 0),
        (5, 1),
        (1, 1),
        (m, 0),
        (m, 1),
        (m, 37),
        (5, 37),
        (0, 37),
        (5, 36),
        (0, 2),
        (0, 10),
        (0, 36),
        (1, 2),
        (2, 2),
        (3, 2),
        (4, 2),
        (5, 2),
        (6, 2),
        (8, 2),
        (255, 2),
        (256, 2),
        (9, 10),
        (11, 10),
        (19, 10),
        (99, 10),
        (100, 10),
        (999, 10),
        (1999, 10),
        (35, 36),
        (36, 36),
        (37, 36),
        (71, 36),
        (72, 36),
        (1295, 36),
        (1296, 36),
        (9, 9),
        (8, 9),
        (16, 16),
        (255, 16),
        (256, 16),
        (65535, 16),
        (0xdead_beef, 16),
        (123_456_789, 10),
        (m, 2),
        (m, 3),
        (m, 8),
        (m, 10),
        (m, 16),
        (m, 36),
        (m - 1, 36),
        (m - 1, 2),
        (1 << 63, 2),
        (1 << 63, 10),
        ((1 << 63) - 1, 2),
        (1 << 32, 10),
        (4_294_967_295, 10),
        (4_294_967_296, 36),
        (4_294_967_297, 2),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let base = match rng.below(12) {
        0 => rng.below(2) as u32,
        1 => 36 + rng.below(3) as u32,
        2 => rng.next_u64() as u32,
        3 => 2,
        4 => 10,
        5 => 16,
        6 => *rng.pick(&[3u32, 8, 36, 35]),
        _ => rng.between(2, 36) as u32,
    };
    let b = base.max(2) as u64;
    let n = match rng.below(10) {
        0 => rng.below(b + 2),
        1 => b - rng.below(2).min(b),
        2 => b * rng.between(1, 4),
        3 => b * b + rng.below(3),
        4 => rng.below(300),
        5 => u64::MAX - rng.below(4),
        6 => 1u64 << rng.below(64),
        7 => rng.next_u64() >> rng.below(64),
        8 => (b - 1) * rng.between(1, 30),
        _ => rng.next_u64(),
    };
    (n, base)
}
