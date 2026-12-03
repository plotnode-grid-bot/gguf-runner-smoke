pub type Input = (i64, i64, u32);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::fixed_mul(i.0, i.1, i.2))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::fixed_mul(i.0, i.1, i.2))
}

pub fn show(i: &Input) -> String {
    format!("fixed_mul({}, {}, {})", i.0, i.1, i.2)
}

const NEAR_MAX: [(i64, i64, u32); 5] = [
    (3, 6_148_914_691_236_517_205, 1),
    (31, 1_190_112_520_884_487_201, 2),
    (9, 8_198_552_921_648_689_607, 3),
    (193_707_721, 761_838_257_287, 4),
    (137, 2_154_364_271_382_137_415, 5),
];

pub fn public_examples() -> Vec<Input> {
    vec![(3, 1, 1), (5, 1, 1), (-3, 1, 1), (6, 6, 2)]
}

pub fn edge_cases() -> Vec<Input> {
    let (lo, hi) = (i64::MIN, i64::MAX);
    vec![
        (0, 0, 0),
        (1, 1, 0),
        (-1, 1, 0),
        (-1, -1, 0),
        (hi, 1, 0),
        (hi, -1, 0),
        (lo, 1, 0),
        (lo, -1, 0),
        (lo, lo, 0),
        (hi, hi, 0),
        (hi, 2, 0),
        (1, 1, 32),
        (0, 0, 32),
        (1, 1, 33),
        (1, 1, u32::MAX),
        (0, 5, 40),
        (1, 1, 1),
        (1, -1, 1),
        (-1, 1, 1),
        (-1, -1, 1),
        (2, 1, 1),
        (3, 3, 1),
        (5, 3, 1),
        (7, 1, 1),
        (-7, 1, 1),
        (-5, 1, 1),
        (1, 1, 2),
        (2, 1, 2),
        (3, 1, 2),
        (5, 1, 2),
        (6, 1, 2),
        (7, 1, 2),
        (10, 1, 2),
        (-2, 1, 2),
        (-6, 1, 2),
        (-10, 1, 2),
        (-3, 1, 2),
        (-5, 1, 2),
        (1, 1, 31),
        (1 << 30, 1, 31),
        ((1 << 30) + 1, 1, 31),
        ((1 << 30) - 1, 1, 31),
        (3 << 30, 1, 31),
        (-(1 << 30), 1, 31),
        (-(3 << 30), 1, 31),
        (-((1 << 30) + 1), 1, 31),
        (1 << 31, 1 << 31, 31),
        (1 << 31, -(1 << 31), 31),
        (hi, hi, 31),
        (hi, 2, 1),
        (hi, 1, 1),
        (hi - 1, 2, 1),
        (hi, 4, 2),
        (hi, 3, 1),
        (hi, 1, 31),
        (hi, 1 << 31, 31),
        (hi, (1 << 31) + 1, 31),
        (hi, (1 << 31) - 1, 31),
        (hi, -(1 << 31), 31),
        (hi, -((1 << 31) + 1), 31),
        (lo, 1 << 31, 31),
        (lo, (1 << 31) + 1, 31),
        (lo, (1 << 31) - 1, 31),
        (lo, -(1 << 31), 31),
        (lo, 1, 1),
        (lo, 3, 1),
        (lo + 1, 1, 1),
        (lo + 1, 1, 2),
        (lo, lo, 31),
        (lo, hi, 31),
        (lo, hi, 0),
        (1 << 62, 2, 1),
        (1 << 62, 2, 0),
        (1 << 62, 4, 1),
        (1 << 62, 4, 2),
        (1 << 62, -4, 1),
        (1 << 62, -2, 0),
        (-(1 << 62), 2, 0),
        (-(1 << 62), 2, 1),
        (hi, 2, 2),
        (hi, 2, 1),
        (hi - 1, 1, 1),
        (hi - 2, 1, 1),
        (hi, hi, 20),
        (3, 6_148_914_691_236_517_205, 1),
        (-3, 6_148_914_691_236_517_205, 1),
        (6_148_914_691_236_517_205, 3, 1),
        (31, 1_190_112_520_884_487_201, 2),
        (-31, 1_190_112_520_884_487_201, 2),
        (9, 8_198_552_921_648_689_607, 3),
        (-9, 8_198_552_921_648_689_607, 3),
        (4_294_967_295, 4_294_967_297, 1),
        (3_037_000_500, 3_037_000_500, 0),
        (3_037_000_499, 3_037_000_499, 0),
        (4_294_967_296, 4_294_967_296, 0),
        (4_294_967_296, 4_294_967_296, 1),
        (4_294_967_296, 2_147_483_648, 0),
        (4_294_967_296, 2_147_483_648, 1),
        (65_536, 65_536, 16),
        (98_304, 98_304, 16),
        (-98_304, 98_304, 16),
    ]
}

fn raw(rng: &mut Rng) -> i64 {
    match rng.below(9) {
        0 => rng.between_i64(-9, 9),
        1 => i64::MAX - rng.below(4) as i64,
        2 => i64::MIN + rng.below(4) as i64,
        3 => rng.between_i64(-100, 100),
        4 => (rng.next_u64() as i64) >> rng.below(64),
        5 => rng.next_u64() as i64,
        6 => *rng.pick(&[1i64 << 62, -(1i64 << 62), 1 << 31, -(1 << 31), 1 << 32, 1 << 16]),
        7 => rng.between_i64(-70_000, 70_000),
        _ => rng.between_i64(-(1 << 40), 1 << 40),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let frac = match rng.below(8) {
        0 => 0,
        1 => 31,
        2 => 32 + rng.below(4) as u32,
        3 | 4 => rng.between(1, 4) as u32,
        _ => rng.between(0, 31) as u32,
    };
    match rng.below(8) {
        7 => {
            // Exact answers that sit just under 2^63 and round up to it.
            let (a, b, f) = *rng.pick(&NEAR_MAX);
            let (a, b) = if rng.chance(1, 2) { (a, b) } else { (b, a) };
            if rng.chance(1, 3) { (-a, b, f) } else { (a, b, f) }
        }
        0 | 1 => (raw(rng), raw(rng), frac),
        2 => {
            // Make exact ties: a * b is an odd multiple of half a unit.
            let f = frac.clamp(1, 31);
            let a = rng.between_i64(-1000, 1000);
            let half = 1i64 << (f - 1);
            let b = half * (2 * rng.between_i64(-5, 5) + 1);
            if rng.chance(1, 2) { (a | 1, b, f) } else { (b, a | 1, f) }
        }
        3 => {
            // Results near the i64 limits.
            let b = 1i64 << frac.min(31);
            let a = if rng.chance(1, 2) { i64::MAX } else { i64::MIN } / 2 + rng.between_i64(-3, 3);
            (a, b * rng.between_i64(1, 2) + rng.between_i64(-1, 1), frac)
        }
        4 => (rng.between_i64(-20, 20), rng.between_i64(-20, 20), rng.between(0, 4) as u32),
        5 => {
            let a = (rng.next_u64() >> 33) as i64 * if rng.chance(1, 2) { 1 } else { -1 };
            (a, rng.between_i64(-(1 << 33), 1 << 33), frac)
        }
        _ => (raw(rng), rng.between_i64(-3, 3), frac),
    }
}
