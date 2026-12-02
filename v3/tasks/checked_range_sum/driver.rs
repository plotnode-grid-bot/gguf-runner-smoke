pub type Input = (i64, i64, i64);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::checked_range_sum(i.0, i.1, i.2))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::checked_range_sum(i.0, i.1, i.2))
}

pub fn show(i: &Input) -> String {
    format!("checked_range_sum({}, {}, {})", i.0, i.1, i.2)
}

pub fn public_examples() -> Vec<Input> {
    vec![(1, 10, 3), (5, 1, 1), (10, 1, -3)]
}

pub fn edge_cases() -> Vec<Input> {
    let (lo, hi) = (i64::MIN, i64::MAX);
    vec![
        (0, 0, 0),
        (1, 10, 0),
        (10, 1, 0),
        (lo, hi, 0),
        (0, 0, 1),
        (0, 0, -1),
        (7, 7, 5),
        (7, 7, -5),
        (7, 7, hi),
        (7, 7, lo),
        (1, 10, 1),
        (1, 10, 2),
        (1, 9, 2),
        (1, 11, 2),
        (1, 10, 9),
        (1, 10, 10),
        (1, 10, 100),
        (10, 1, -1),
        (10, 1, -9),
        (10, 1, -10),
        (-10, 10, 5),
        (10, -10, -5),
        (-10, 10, 7),
        (10, -10, -7),
        (0, 10, -1),
        (3, 2, 1),
        (-3, -4, 1),
        (1, 10, -1),
        (-5, 5, -3),
        (5, -5, 3),
        (1, 0, 1),
        (0, 1, -1),
        (lo, hi, 1),
        (hi, lo, -1),
        (lo, hi, -1),
        (hi, lo, 1),
        (lo, lo, 1),
        (hi, hi, -1),
        (lo, hi, hi),
        (lo, hi, lo),
        (hi, lo, lo),
        (hi, lo, hi),
        (lo, hi, 2),
        (lo, hi, 3),
        (lo, hi, 1 << 62),
        (lo, hi, 1 << 40),
        (hi, lo, -(1 << 62)),
        (0, hi, 1),
        (0, hi, 2),
        (0, hi, hi),
        (1, hi, 1),
        (lo, 0, 1),
        (lo, -1, 1),
        (lo + 1, hi, 1),
        (-hi, hi, 1),
        (-hi, hi, 3),
        (hi - 10, hi, 3),
        (hi - 10, hi, 1),
        (hi, hi - 10, -3),
        (lo + 10, lo, -3),
        (lo, lo + 10, 3),
        (lo, lo + 10, 4),
        // 1 + 2 + ... + 4294967295 fits; one more term does not.
        (1, 4_294_967_295, 1),
        (1, 4_294_967_296, 1),
        (-1, -4_294_967_295, -1),
        (-1, -4_294_967_296, -1),
        (0, 4_294_967_295, 1),
        (0, 4_294_967_296, 1),
        (4_294_967_296, 0, -1),
        (4_294_967_295, 0, -1),
        (-4_294_967_295, 0, 1),
        (-4_294_967_296, 0, 1),
        // Sums in 2^62 .. 2^63 (the n * (first + last) product is above 2^63).
        (1, 3_037_000_500, 1),
        (1, 4_000_000_000, 1),
        (0, 4_200_000_000, 1),
        (-4_200_000_000, 0, 1),
        (0, 8_000_000_000, 2),
        (0, 12_000_000_000, 3),
        (1_000_000_000_000_000_000, 1_000_000_000_000_000_010, 5),
        (4_611_686_018_427_387_904, 4_611_686_018_427_387_905, 1),
        (4_611_686_018_427_387_903, 4_611_686_018_427_387_904, 1),
        (4_611_686_018_427_387_904, 4_611_686_018_427_387_904, 1),
        (-4_611_686_018_427_387_904, -4_611_686_018_427_387_905, -1),
        (hi, hi - 1, -1),
        (hi - 1, hi, 1),
        (lo, lo + 1, 1),
        (lo + 1, lo, -1),
        (hi / 2 + 1, hi, 1),
        (hi / 2, hi, 1),
    ]
}

fn pt(rng: &mut Rng) -> i64 {
    match rng.below(7) {
        0 => i64::MAX - rng.below(5) as i64,
        1 => i64::MIN + rng.below(5) as i64,
        2 => rng.between_i64(-3, 3),
        3 => rng.between_i64(-3_000_000_000, 3_000_000_000),
        4 => (rng.next_u64() as i64) >> rng.below(64),
        5 => *rng.pick(&[1i64 << 62, -(1i64 << 62), 1 << 31, -(1 << 31), 1 << 32]),
        _ => rng.between_i64(-1000, 1000),
    }
}

fn stp(rng: &mut Rng) -> i64 {
    let s = match rng.below(7) {
        0 => 1,
        1 => 2,
        2 => rng.between_i64(1, 12),
        3 => rng.between_i64(1, 1 << 20),
        4 => rng.between_i64(1, 1 << 40),
        5 => i64::MAX - rng.below(3) as i64,
        _ => (rng.next_u64() >> 1) as i64 | 1,
    };
    if rng.chance(2, 5) { -s } else { s }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let case = match rng.below(9) {
        0 => (rng.between_i64(-20, 20), rng.between_i64(-20, 20), rng.between_i64(-5, 5)),
        1 => {
            // Triangular numbers around the i64 limit.
            let n = 4_294_967_295i64 + rng.between_i64(-3, 3);
            if rng.chance(1, 2) { (1, n, 1) } else { (-1, -n, -1) }
        }
        2 => {
            // Sums between 2^62 and 2^63.
            let n = rng.between_i64(3_037_000_500, 4_294_967_300);
            let step = rng.between_i64(1, 3);
            let sgn = if rng.chance(1, 2) { 1 } else { -1 };
            (0, sgn * n * step, sgn * step)
        }
        3 => (pt(rng), pt(rng), stp(rng)),
        4 => {
            // Walk a known number of steps from a start.
            let step = stp(rng);
            let k = rng.between(0, 20) as i128;
            let end = pt(rng) as i128;
            let start = end - k * step as i128;
            let start = i64::try_from(start).unwrap_or(pt(rng));
            (start, end as i64, step)
        }
        5 => {
            let p = pt(rng);
            (p, p, if rng.chance(1, 2) { stp(rng) } else { -stp(rng) })
        }
        6 => {
            let x = pt(rng).checked_abs().unwrap_or(i64::MAX);
            (-x, x, if rng.chance(1, 2) { 1 } else { rng.between_i64(1, 9) })
        }
        7 => (i64::MIN + rng.below(3) as i64, i64::MAX - rng.below(3) as i64, if rng.chance(1, 2) { stp(rng) } else { -stp(rng) }),
        _ => {
            // A direction that may disagree with the sign of step.
            let a = pt(rng);
            let b = pt(rng);
            (a, b, rng.between_i64(-3, 3))
        }
    };
    case
}
