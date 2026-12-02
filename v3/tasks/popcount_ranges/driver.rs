pub type Input = (u32, u32, u32);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::popcount_ranges(i.0, i.1, i.2))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::popcount_ranges(i.0, i.1, i.2))
}

pub fn show(i: &Input) -> String {
    format!("popcount_ranges({}, {}, {})", i.0, i.1, i.2)
}

pub fn public_examples() -> Vec<Input> {
    vec![(0, 7, 2), (5, 6, 2), (6, 5, 2)]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u32::MAX;
    vec![
        (0, 0, 0),
        (0, 0, 1),
        (1, 1, 1),
        (1, 1, 0),
        (0, 1, 0),
        (0, 1, 1),
        (1, 0, 0),
        (1, 0, 1),
        (m, 0, 1),
        (m, m - 1, 32),
        (0, 7, 0),
        (0, 7, 1),
        (0, 7, 3),
        (0, 7, 4),
        (1, 7, 0),
        (1, 7, 1),
        (3, 3, 2),
        (3, 4, 1),
        (3, 4, 2),
        (4, 4, 1),
        (8, 15, 1),
        (8, 15, 4),
        (7, 8, 1),
        (7, 8, 3),
        (100, 200, 3),
        (100, 200, 4),
        (255, 256, 8),
        (255, 256, 1),
        (0, 255, 8),
        (0, 256, 1),
        (m, m, 32),
        (m, m, 31),
        (m, m, 33),
        (m - 1, m, 31),
        (m - 1, m, 32),
        (m - 1, m, 0),
        (0, m, 0),
        (0, m, 1),
        (0, m, 2),
        (0, m, 16),
        (0, m, 31),
        (0, m, 32),
        (0, m, 33),
        (0, m, 100),
        (0, m, m),
        (1, m, 0),
        (1, m, 16),
        (1, m, 32),
        (2, m, 31),
        (0, m - 1, 32),
        (0, m - 1, 31),
        (1 << 31, m, 16),
        (1 << 31, m, 1),
        ((1 << 31) - 1, 1 << 31, 1),
        ((1 << 31) - 1, 1 << 31, 31),
        (0, (1 << 31) - 1, 31),
        (0, (1 << 31) - 1, 32),
        (0x1234_5678, 0x9abc_def0, 13),
        (0x0000_ffff, 0x0001_0000, 16),
        (0x0000_ffff, 0x0001_0000, 1),
        (1000, 1_000_000_000, 5),
        (0, 1 << 20, 1),
        (0, (1 << 20) - 1, 20),
    ]
}

fn bound(rng: &mut Rng) -> u32 {
    match rng.below(8) {
        0 => 0,
        1 => u32::MAX - rng.below(3) as u32,
        2 => rng.below(40) as u32,
        3 => 1u32 << rng.below(32),
        4 => (1u32 << rng.below(32)).wrapping_sub(1),
        5 => rng.next_u64() as u32,
        6 => (rng.next_u64() as u32) >> rng.below(32),
        _ => rng.between(0, 300) as u32,
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let k = match rng.below(8) {
        0 => 0,
        1 => 1,
        2 => rng.between(2, 5) as u32,
        3 => rng.between(14, 18) as u32,
        4 => rng.between(30, 34) as u32,
        5 => rng.between(33, 100) as u32,
        6 => rng.next_u64() as u32,
        _ => rng.between(0, 32) as u32,
    };
    let (lo, hi) = match rng.below(6) {
        0 => (0, u32::MAX),
        1 => {
            let a = bound(rng);
            let span = rng.between(0, 70) as u32;
            (a, a.saturating_add(span))
        }
        2 => (bound(rng), bound(rng)),
        3 => {
            let a = bound(rng);
            let b = bound(rng);
            (a.min(b), a.max(b))
        }
        4 => (rng.below(3) as u32, u32::MAX - rng.below(3) as u32),
        _ => (bound(rng), u32::MAX),
    };
    (lo, hi, k)
}
