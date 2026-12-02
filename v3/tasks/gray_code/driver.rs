pub type Input = (u64, u32, bool);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::gray_code(i.0, i.1, i.2))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::gray_code(i.0, i.1, i.2))
}

pub fn show(i: &Input) -> String {
    format!("gray_code({}, {}, {})", i.0, i.1, i.2)
}

pub fn public_examples() -> Vec<Input> {
    vec![(5, 3, true), (7, 3, false), (8, 3, true), (8, 3, false)]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u64::MAX;
    let mut v = vec![
        (0, 0, true),
        (0, 0, false),
        (1, 0, true),
        (0, 65, true),
        (0, 65, false),
        (0, u32::MAX, true),
        (m, 65, false),
        (m, 100, true),
        (0, 1, true),
        (1, 1, true),
        (1, 1, false),
        (2, 1, true),
        (2, 1, false),
        (3, 2, true),
        (3, 2, false),
        (4, 2, true),
        (4, 2, false),
        (2, 2, true),
        (2, 2, false),
        (1, 2, true),
        (1, 2, false),
        (15, 4, true),
        (15, 4, false),
        (16, 4, true),
        (16, 4, false),
        (1 << 32, 32, true),
        (1 << 32, 32, false),
        (1 << 32, 33, true),
        (1 << 32, 33, false),
        ((1 << 32) - 1, 32, true),
        ((1 << 32) - 1, 32, false),
        (m, 64, true),
        (m, 64, false),
        (m, 63, true),
        (m, 63, false),
        (m >> 1, 63, true),
        (m >> 1, 63, false),
        (1 << 63, 64, true),
        (1 << 63, 64, false),
        (1 << 63, 63, true),
        (1 << 63, 63, false),
        (1 << 62, 63, false),
        (0, 64, true),
        (0, 64, false),
        (1, 64, false),
        (0x8000_0000_0000_0001, 64, false),
        (0xAAAA_AAAA_AAAA_AAAA, 64, false),
        (0x5555_5555_5555_5555, 64, false),
        (0x0000_0001_0000_0000, 64, false),
        (0x0000_0100_0000_0000, 64, false),
    ];
    for w in [8u32, 16, 31, 33, 48] {
        v.push(((1u64 << w) - 1, w, false));
        v.push((1u64 << (w - 1), w, false));
        v.push((1u64 << w, w, false));
    }
    v
}

pub fn random_case(rng: &mut Rng) -> Input {
    let width = match rng.below(10) {
        0 => rng.below(2) as u32,
        1 => 64,
        2 => 65 + rng.below(40) as u32,
        3 => rng.between(1, 4) as u32,
        4 => rng.between(30, 34) as u32,
        5 => *rng.pick(&[63u32, 64, 1, 8, 16]),
        _ => rng.between(1, 64) as u32,
    };
    let bits = width.min(64);
    let full = if bits >= 64 { u64::MAX } else { (1u64 << bits) - 1 };
    let value = match rng.below(9) {
        0 => rng.below(4),
        1 => full,
        2 => if bits < 64 { 1u64 << bits } else { 0 },
        3 => if bits < 64 { (1u64 << bits).wrapping_add(rng.below(3)) } else { 1 },
        4 => 1u64 << rng.below(64),
        5 => rng.next_u64(),
        6 => 1u64 << rng.below(bits.max(1) as u64),
        _ => rng.next_u64() & full,
    };
    (value, width, rng.chance(1, 2))
}
