pub type Input = (u64, u64, u64);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::mod_pow_checked(i.0, i.1, i.2))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::mod_pow_checked(i.0, i.1, i.2))
}

pub fn show(i: &Input) -> String {
    format!("mod_pow_checked({}, {}, {})", i.0, i.1, i.2)
}

pub fn public_examples() -> Vec<Input> {
    vec![(2, 10, 1000), (7, 0, 5), (7, 0, 1), (5, 3, 0)]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u64::MAX;
    vec![
        (0, 0, 0),
        (0, 0, 1),
        (0, 0, 2),
        (0, 0, 3),
        (0, 1, 3),
        (0, 5, 3),
        (1, 0, 0),
        (1, 0, 1),
        (1, 0, 2),
        (1, 5, 0),
        (1, 5, 1),
        (2, 0, 2),
        (2, 1, 2),
        (2, 2, 2),
        (2, 3, 1),
        (3, 4, 5),
        (3, 4, 4),
        (10, 1, 7),
        (10, 2, 7),
        (7, 3, 7),
        (14, 3, 7),
        (m, 0, 1),
        (m, 0, 2),
        (m, 0, m),
        (m, 0, m - 1),
        (m, 1, m),
        (m, 1, m - 1),
        (m, 2, m),
        (m - 1, 2, m),
        (m - 1, 3, m),
        (m - 1, m, m),
        (m, m, m),
        (m, m, m - 1),
        (2, m, m),
        (2, m, m - 1),
        (3, m, m),
        (m, m, 2),
        (m, m, 3),
        (m, m, 1),
        (m, m, 0),
        (0, m, m),
        (1, m, m),
        (1, m, 2),
        (2, 64, m),
        (2, 63, m),
        (2, 32, 1 << 32),
        (2, 64, 1 << 63),
        (3, 1 << 63, 1 << 63),
        (5, 1 << 40, (1 << 63) + 1),
        (1 << 63, 2, (1 << 63) + 1),
        (1 << 63, 3, 1 << 62),
        (4_294_967_296, 2, m),
        (4_294_967_295, 2, m),
        (4_294_967_297, 5, 4_294_967_311),
        (1_000_000_007, 1_000_000_006, 1_000_000_007),
        (12345, 6789, 4_294_967_296),
        (u64::MAX / 2, u64::MAX / 3, u64::MAX / 5),
    ]
}

fn modulus(rng: &mut Rng) -> u64 {
    match rng.below(9) {
        0 => 0,
        1 => 1,
        2 => 2,
        3 => rng.between(3, 50),
        4 => u64::MAX - rng.below(4),
        5 => (1u64 << rng.between(31, 63)) + rng.below(3) - 1,
        6 => rng.next_u64() >> rng.below(40),
        7 => rng.between(1 << 30, 1 << 34),
        _ => rng.next_u64() | (1 << 63),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let m = modulus(rng);
    let base = match rng.below(8) {
        0 => 0,
        1 => 1,
        2 => rng.below(10),
        3 => m.wrapping_sub(rng.below(3)),
        4 => u64::MAX - rng.below(3),
        5 => m.wrapping_add(rng.below(5)),
        6 => rng.next_u64() >> rng.below(64),
        _ => rng.next_u64(),
    };
    let exp = match rng.below(8) {
        0 => 0,
        1 => 1,
        2 => 2,
        3 => rng.below(30),
        4 => u64::MAX - rng.below(3),
        5 => 1u64 << rng.below(64),
        6 => rng.next_u64() >> rng.below(64),
        _ => rng.next_u64(),
    };
    (base, exp, m)
}
