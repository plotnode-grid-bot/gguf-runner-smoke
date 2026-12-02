pub type Input = ((i64, i64), (i64, i64));

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::add_fractions(i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::add_fractions(i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("add_fractions({:?}, {:?})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![((1, 2), (1, 3)), ((1, -2), (1, 3))]
}

pub fn edge_cases() -> Vec<Input> {
    let (lo, hi) = (i64::MIN, i64::MAX);
    vec![
        ((0, 1), (0, 1)),
        ((0, 5), (0, -7)),
        ((1, 0), (1, 2)),
        ((1, 2), (1, 0)),
        ((0, 0), (0, 0)),
        ((1, 2), (-1, 2)),
        ((1, 2), (1, 2)),
        ((2, 4), (3, 6)),
        ((-2, -4), (-3, -6)),
        ((1, 6), (1, 3)),
        ((1, 6), (-1, 6)),
        ((5, -10), (0, 3)),
        ((-1, 3), (-1, 6)),
        ((7, 1), (-7, 1)),
        ((1, 4), (3, -4)),
        ((hi, 1), (1, 1)),
        ((hi, 1), (0, 1)),
        ((lo, 1), (-1, 1)),
        ((lo, 1), (0, 5)),
        ((lo, 1), (1, 1)),
        ((lo, -1), (0, 1)),
        ((lo, 1), (lo, 1)),
        ((lo, lo), (lo, lo)),
        ((lo, -1), (lo, 1)),
        ((lo, lo), (0, 3)),
        ((1, hi), (1, hi)),
        ((1, hi), (1, hi - 1)),
        ((hi, hi), (hi, hi)),
        ((hi, hi), (lo, hi)),
        ((hi, lo), (hi, lo)),
        ((lo, hi), (lo, hi)),
        ((lo, hi), (hi, hi)),
        ((1, lo), (1, lo)),
        ((1, lo), (-1, lo)),
        ((1, lo), (1, hi)),
        ((hi, 2), (hi, 2)),
        ((hi, 2), (1, 2)),
        ((hi, 2), (-hi, 2)),
        ((1, 3_037_000_500), (1, 3_037_000_501)),
        ((3_037_000_500, 1), (3_037_000_500, 1)),
        ((4_611_686_018_427_387_904, 3), (4_611_686_018_427_387_904, 6)),
        ((lo + 1, lo), (0, 1)),
        ((lo, 3), (1, 3)),
        ((2, lo), (3, 4)),
    ]
}

fn big(rng: &mut Rng) -> i64 {
    match rng.below(6) {
        0 => i64::MAX - rng.below(3) as i64,
        1 => i64::MIN + rng.below(3) as i64,
        2 => 3_037_000_500 + rng.between_i64(-2, 2),
        3 => (rng.next_u64() as i64) >> rng.below(40),
        4 => rng.between_i64(-3_000_000_000, 3_000_000_000),
        _ => (rng.next_u64() >> 1) as i64 | (1 << 61),
    }
}

fn small(rng: &mut Rng) -> i64 {
    rng.between_i64(-12, 12)
}

// A small fraction scaled by a large factor so the pair is not in lowest terms.
fn scaled(rng: &mut Rng) -> (i64, i64) {
    let p = small(rng);
    let q = rng.between_i64(1, 12) * if rng.chance(1, 4) { -1 } else { 1 };
    let top = p.unsigned_abs().max(q.unsigned_abs()).max(1);
    let kmax = (i64::MAX as u64) / top;
    let k = match rng.below(3) {
        0 => kmax,
        1 => kmax - rng.below(kmax.min(5)),
        _ => rng.between(1, kmax),
    } as i64;
    (p * k, q * k)
}

fn den(rng: &mut Rng) -> i64 {
    let d = if rng.chance(1, 2) { big(rng) } else { small(rng) };
    if d == 0 { 1 } else { d }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let (a, b) = match rng.below(8) {
        0 => ((small(rng), small(rng)), (small(rng), small(rng))),
        1 => {
            let d = den(rng);
            let e = if rng.chance(1, 3) { d.checked_neg().unwrap_or(d) } else { d };
            ((big(rng), d), (big(rng), e))
        }
        2 | 3 => (scaled(rng), scaled(rng)),
        4 => {
            let pool = [i64::MIN, i64::MIN + 1, i64::MAX, -1, 1, 0, 2, -2];
            let mut p = [0i64; 4];
            for x in p.iter_mut() {
                *x = *rng.pick(&pool);
            }
            ((p[0], p[1]), (p[2], p[3]))
        }
        5 => ((big(rng), small(rng)), (big(rng), den(rng))),
        6 => {
            let s = scaled(rng);
            (s, (-s.0, s.1))
        }
        _ => ((big(rng), den(rng)), (small(rng), big(rng))),
    };
    let (mut a, mut b) = (a, b);
    if rng.chance(1, 14) {
        if rng.chance(1, 2) { a.1 = 0 } else { b.1 = 0 }
    }
    (a, b)
}
