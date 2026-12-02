pub type Input = (u64, u32, usize, usize);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::to_base(i.0, i.1, i.2, i.3))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::to_base(i.0, i.1, i.2, i.3))
}

pub fn show(i: &Input) -> String {
    format!("to_base({}, {}, {}, {})", i.0, i.1, i.2, i.3)
}

pub fn public_examples() -> Vec<Input> {
    vec![(255, 2, 0, 4), (5, 2, 8, 4), (255, 16, 0, 3), (5, 37, 0, 3)]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u64::MAX;
    vec![
        (0, 10, 0, 3),
        (0, 2, 0, 1),
        (0, 2, 1, 1),
        (0, 2, 5, 2),
        (0, 2, 4, 2),
        (0, 36, 3, 3),
        (1, 2, 0, 1),
        (5, 10, 0, 1),
        (123, 10, 0, 1),
        (123, 10, 0, 2),
        (123, 10, 0, 3),
        (123, 10, 0, 4),
        (123, 10, 0, 100),
        (123, 10, 0, usize::MAX),
        (1234, 10, 0, 3),
        (123_456, 10, 0, 3),
        (1_234_567, 10, 0, 3),
        (12, 10, 5, 3),
        (12, 10, 6, 3),
        (12, 10, 7, 3),
        (12, 10, 3, 3),
        (12, 10, 2, 3),
        (12, 10, 1, 3),
        (12, 10, 4, 2),
        (12, 10, 4, 4),
        (12, 10, 4, 5),
        (12345, 10, 3, 2),
        (255, 16, 0, 1),
        (255, 16, 0, 2),
        (255, 16, 4, 2),
        (255, 16, 5, 2),
        (255, 16, 5, 5),
        (48879, 16, 0, 2),
        (10, 16, 0, 4),
        (35, 36, 0, 4),
        (36, 36, 0, 4),
        (35, 36, 2, 1),
        (1295, 36, 0, 1),
        (1296, 36, 0, 1),
        (9, 9, 0, 1),
        (8, 9, 0, 1),
        (m, 2, 0, 8),
        (m, 2, 0, 64),
        (m, 2, 0, 65),
        (m, 2, 100, 7),
        (m, 8, 0, 3),
        (m, 10, 0, 3),
        (m, 16, 0, 4),
        (m, 36, 0, 5),
        (m, 36, 0, 100),
        (m, 3, 0, 1),
        (m - 1, 7, 30, 6),
        (1 << 63, 2, 0, 8),
        (255, 1, 0, 3),
        (255, 0, 0, 3),
        (255, 37, 0, 3),
        (255, 36, 0, 3),
        (255, 2, 0, 0),
        (255, 10, 0, 0),
        (0, 10, 0, 0),
        (255, 1, 0, 0),
        (255, u32::MAX, 0, 3),
        (255, 37, 5, 0),
        (255, 100, 5, 2),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let value = match rng.below(7) {
        0 => 0,
        1 => rng.below(40),
        2 => 1u64 << rng.below(64),
        3 => u64::MAX - rng.below(3),
        4 => rng.below(100_000),
        _ => rng.next_u64() >> rng.below(64),
    };
    let base = match rng.below(12) {
        0 => *rng.pick(&[0u32, 1, 37, 38, 100, u32::MAX]),
        1 => 2,
        2 => 36,
        3 => 10,
        4 => 16,
        _ => rng.between(2, 36) as u32,
    };
    let width = match rng.below(6) {
        0 | 1 => 0,
        2 => rng.below(4) as usize,
        3 => rng.below(13) as usize,
        4 => rng.below(101) as usize,
        _ => *rng.pick(&[1usize, 8, 20, 32, 64, 65, 100]),
    };
    let group = match rng.below(12) {
        0 => 0,
        1 => *rng.pick(&[100usize, 1000, usize::MAX]),
        2 => 1,
        3 | 4 | 5 => 3,
        6 | 7 => 4,
        _ => rng.between(1, 9) as usize,
    };
    (value, base, width, group)
}
