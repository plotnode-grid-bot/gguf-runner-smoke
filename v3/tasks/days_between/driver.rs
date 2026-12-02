pub type Input = ((i32, u32, u32), (i32, u32, u32));

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::days_between(i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::days_between(i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("days_between({:?}, {:?})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![
        ((2024, 2, 28), (2024, 3, 1)),
        ((2000, 1, 1), (1999, 12, 31)),
        ((1900, 2, 29), (2000, 1, 1)),
    ]
}

pub fn edge_cases() -> Vec<Input> {
    let ok = (2001, 6, 15);
    vec![
        ((1, 1, 1), (1, 1, 1)),
        ((1, 1, 1), (1, 1, 2)),
        ((1, 1, 1), (9999, 12, 31)),
        ((9999, 12, 31), (1, 1, 1)),
        ((9999, 12, 31), (9999, 12, 31)),
        ((9999, 12, 30), (9999, 12, 31)),
        ((0, 1, 1), ok),
        (ok, (0, 1, 1)),
        ((0, 12, 31), (1, 1, 1)),
        ((10000, 1, 1), ok),
        (ok, (10000, 1, 1)),
        ((-1, 1, 1), ok),
        ((i32::MAX, 1, 1), ok),
        ((i32::MIN, 1, 1), (i32::MIN, 1, 1)),
        ((2000, 0, 1), ok),
        (ok, (2000, 0, 1)),
        ((2000, 13, 1), ok),
        (ok, (2000, 13, 1)),
        ((2000, u32::MAX, 1), ok),
        ((2000, 1, 0), ok),
        (ok, (2000, 1, 0)),
        ((2000, 1, 32), ok),
        ((2000, 4, 31), ok),
        ((2000, 4, 30), (2000, 5, 1)),
        ((2000, 2, 29), (2000, 3, 1)),
        ((2000, 2, 30), ok),
        ((1900, 2, 29), ok),
        (ok, (1900, 2, 29)),
        ((1900, 2, 28), (1900, 3, 1)),
        ((2024, 2, 29), (2025, 2, 28)),
        ((2023, 2, 29), ok),
        ((2100, 2, 29), ok),
        ((2100, 2, 28), (2100, 3, 1)),
        ((1600, 2, 29), (1600, 3, 1)),
        ((2400, 2, 29), (2400, 3, 1)),
        ((1700, 2, 29), ok),
        ((1800, 2, 28), (1800, 3, 1)),
        ((4, 2, 29), (4, 3, 1)),
        ((100, 2, 29), ok),
        ((400, 2, 29), (400, 3, 1)),
        ((1999, 12, 31), (2000, 12, 31)),
        ((2000, 12, 31), (2001, 12, 31)),
        ((2000, 1, 1), (2100, 1, 1)),
        ((1, 1, 1), (401, 1, 1)),
        ((1, 1, 1), (101, 1, 1)),
        ((1, 1, 1), (5, 1, 1)),
        ((1, 1, 1), (2, 1, 1)),
        ((1970, 1, 1), (2038, 1, 19)),
        ((1582, 10, 4), (1582, 10, 15)),
        ((9999, 2, 29), ok),
        ((9996, 2, 29), (9996, 3, 1)),
    ]
}

fn year(rng: &mut Rng) -> i32 {
    match rng.below(10) {
        0 => *rng.pick(&[1, 9999, 4, 100, 400, 1900, 2000, 2100, 1600, 2024, 2023]),
        1 => rng.between(1, 10) as i32,
        2 => rng.between(1895, 2105) as i32,
        3 => rng.between(1, 9999) as i32,
        4 => *rng.pick(&[0, 10000, -1, 10001, i32::MAX, i32::MIN]),
        5 => (rng.between(1, 24) * 400) as i32 + rng.between_i64(-1, 1) as i32,
        6 => (rng.between(1, 99) * 100) as i32 + rng.between_i64(-1, 1) as i32,
        _ => rng.between(1990, 2030) as i32,
    }
}

fn date(rng: &mut Rng) -> (i32, u32, u32) {
    let y = year(rng);
    let m = match rng.below(10) {
        0 => rng.below(3) as u32,
        1 => 12 + rng.below(3) as u32,
        2 => *rng.pick(&[2u32, 2, 2]),
        _ => rng.between(1, 12) as u32,
    };
    let d = match rng.below(8) {
        0 => rng.below(2) as u32,
        1 => 28 + rng.below(5) as u32,
        2 => 29 + rng.below(3) as u32,
        3 => 31 + rng.below(3) as u32,
        4 => 1,
        _ => rng.between(1, 30) as u32,
    };
    (y, m, d)
}

pub fn random_case(rng: &mut Rng) -> Input {
    let a = date(rng);
    let b = match rng.below(4) {
        0 => date(rng),
        1 => {
            // Close to a: same year, or the year before or after.
            let (y, m, d) = a;
            (y.saturating_add(rng.between_i64(-1, 1) as i32), m, d.saturating_add(rng.below(3) as u32).min(31))
        }
        2 => (a.0, rng.between(1, 12) as u32, rng.between(1, 31) as u32),
        _ => {
            let (y, m, d) = date(rng);
            (y.clamp(1, 9999), m.clamp(1, 12), d.clamp(1, 28))
        }
    };
    if rng.chance(1, 8) { (b, a) } else { (a, b) }
}
