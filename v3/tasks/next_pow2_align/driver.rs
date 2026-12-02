pub type Input = (u64, u64);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::next_pow2_align(i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::next_pow2_align(i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("next_pow2_align({}, {})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![(13, 8), (16, 8), (5, 6), (u64::MAX, 2)]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u64::MAX;
    vec![
        (0, 0),
        (7, 0),
        (m, 0),
        (0, 1),
        (0, 2),
        (0, 8),
        (0, 1 << 63),
        (1, 1),
        (1, 2),
        (1, 3),
        (3, 3),
        (2, 3),
        (6, 6),
        (12, 12),
        (9, 10),
        (8, 12),
        (7, 8),
        (8, 8),
        (9, 8),
        (15, 16),
        (17, 16),
        (31, 32),
        (4096, 4096),
        (4095, 4096),
        (4097, 4096),
        (100, 64),
        (100, 100),
        (100, 127),
        (100, 129),
        (m, 1),
        (m, 3),
        (m, 4),
        (m, 1 << 63),
        (m, (1 << 63) + 1),
        (m - 1, 1),
        (m - 1, 2),
        (m - 1, 4),
        (m - 2, 2),
        (m - 3, 4),
        (m - 3, 8),
        (m - 4, 4),
        (m - 4, 8),
        (m - 7, 8),
        (m - 8, 8),
        (m - 8, 16),
        (m - 15, 16),
        (m - 16, 16),
        (m - 17, 16),
        (1 << 63, 1 << 63),
        ((1 << 63) - 1, 1 << 63),
        ((1 << 63) + 1, 1 << 63),
        ((1 << 63) + 1, 1 << 62),
        ((1 << 63) + 1, 1 << 32),
        ((1 << 62) + 1, 1 << 62),
        (1 << 62, 1 << 62),
        (m - ((1 << 62) - 1), 1 << 62),
        (m - (1 << 62), 1 << 62),
        (m - (1 << 63) + 1, 1 << 63),
        (m - (1 << 63), 1 << 63),
        (1, 1 << 63),
        (1, 1 << 62),
        (1u64 << 32, 1 << 32),
        ((1u64 << 32) + 1, 1 << 32),
        (4_294_967_295, 4_294_967_296),
        (4_294_967_297, 4_294_967_296),
        (m, 1 << 32),
        (m, 1 << 31),
        (0xdead_beef, 0x1000),
        (0xdead_beef, 1 << 20),
    ]
}

fn offset(rng: &mut Rng, align: u64) -> u64 {
    let m = u64::MAX;
    match rng.below(9) {
        0 => rng.below(40),
        1 => m - rng.below(20),
        2 => 0,
        3 if align.is_power_of_two() => {
            // A multiple of align, maybe at the very top of the range.
            let k = (m / align).saturating_sub(rng.below(3));
            k * align + if rng.chance(1, 3) { rng.below(align.min(4)) } else { 0 }
        }
        4 if align.is_power_of_two() => {
            // One below, at, or one above a multiple.
            let k = rng.below((m / align).max(1));
            (k * align).wrapping_add(rng.below(3)).wrapping_sub(1)
        }
        5 => rng.next_u64() >> rng.below(64),
        6 => 1u64 << rng.below(64),
        7 => m - rng.below(1 << 20),
        _ => rng.next_u64(),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let align = match rng.below(10) {
        0 => rng.below(3),
        1 => rng.between(3, 40),
        2 => rng.next_u64() >> rng.below(64),
        3 => (1u64 << rng.below(64)) + if rng.chance(1, 2) { 1 } else { 0 },
        4 => (1u64 << rng.between(1, 63)) - 1,
        5 => 1u64 << rng.between(60, 63),
        _ => 1u64 << rng.below(13),
    };
    (offset(rng, align), align)
}
