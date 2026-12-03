pub type Input = (i64, i64);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::round_to_multiple(i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::round_to_multiple(i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("round_to_multiple({}, {})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![(7, 3), (8, 3), (7, 2), (-7, 2)]
}

pub fn edge_cases() -> Vec<Input> {
    let (lo, hi) = (i64::MIN, i64::MAX);
    vec![
        (0, 0),
        (5, 0),
        (-5, 0),
        (hi, 0),
        (5, -1),
        (5, -3),
        (5, lo),
        (lo, lo),
        (lo, -1),
        (0, 1),
        (0, 5),
        (0, hi),
        (1, 1),
        (-1, 1),
        (hi, 1),
        (lo, 1),
        (1, 2),
        (-1, 2),
        (2, 2),
        (3, 2),
        (-3, 2),
        (5, 10),
        (-5, 10),
        (4, 10),
        (-4, 10),
        (15, 10),
        (-15, 10),
        (14, 10),
        (-14, 10),
        (25, 10),
        (-25, 10),
        (1, 3),
        (2, 3),
        (-1, 3),
        (-2, 3),
        (3, 3),
        (-3, 3),
        (1, hi),
        (-1, hi),
        (hi, hi),
        (lo, hi),
        (lo + 1, hi),
        (hi / 2, hi),
        (hi / 2 + 1, hi),
        (-(hi / 2) - 1, hi),
        (-(hi / 2) - 2, hi),
        (hi, 2),
        (hi - 1, 2),
        (hi, 3),
        (hi, 10),
        (hi - 4, 10),
        (hi - 5, 10),
        (hi, 1 << 62),
        (hi, 1 << 61),
        (lo, 2),
        (lo + 1, 2),
        (lo + 2, 2),
        (lo, 3),
        (lo + 1, 10),
        (lo, 10),
        (lo + 4, 10),
        (lo, 1 << 62),
        (lo + 1, 1 << 62),
        (lo, 1 << 61),
        (-(1 << 62), 1 << 62),
        (-(1 << 62) - 1, 1 << 62),
        (1 << 62, 1 << 62),
        ((1 << 62) + 1, 1 << 62),
        (hi - 1, 1 << 62),
        ((1 << 62) + (1 << 61), 1 << 62),
        (-(1 << 62) - (1 << 61), 1 << 62),
        (9_223_372_036_854_775_805, 6),
        (-9_223_372_036_854_775_805, 6),
        (9_223_372_036_854_775_800, 6),
    ]
}

fn val(rng: &mut Rng) -> i64 {
    match rng.below(8) {
        0 => rng.between_i64(-12, 12),
        1 => i64::MAX - rng.below(12) as i64,
        2 => i64::MIN + rng.below(12) as i64,
        3 => rng.between_i64(-1000, 1000),
        4 => (rng.next_u64() as i64) >> rng.below(64),
        5 => rng.next_u64() as i64,
        6 => *rng.pick(&[1i64 << 62, -(1i64 << 62), 1 << 40, -(1 << 40)]),
        _ => rng.between_i64(-100_000, 100_000),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let step = match rng.below(9) {
        0 => rng.between_i64(-3, 0),
        1 => 1,
        2 => 2,
        3 => rng.between_i64(1, 12),
        4 => rng.between_i64(1, 1000),
        5 => i64::MAX - rng.below(4) as i64,
        6 => 1i64 << rng.below(63),
        7 => (rng.next_u64() >> 1 >> rng.below(63)) as i64,
        _ => rng.between_i64(1, 1 << 40),
    };
    match rng.below(6) {
        0 | 1 => (val(rng), step),
        2 if step > 0 => {
            // An exact tie: a multiple plus half a step (needs an even step).
            let half = step / 2;
            let k = rng.between_i64(-4, 4) as i128;
            let x = k * (2 * half) as i128 + half as i128;
            (i64::try_from(x).unwrap_or(half), half * 2)
        }
        3 if step > 0 => {
            // Next to a multiple, near either end of the range.
            let m = (i64::MAX / step) as i128 * step as i128;
            let near = rng.between_i64(-3, 3) as i128;
            let x = if rng.chance(1, 2) { m + near + step as i128 / 2 } else { -m - near - step as i128 / 2 };
            (i64::try_from(x).unwrap_or(i64::MAX), step)
        }
        4 => (rng.between_i64(-30, 30), rng.between_i64(1, 8)),
        _ => (val(rng), val(rng)),
    }
}
