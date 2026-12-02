pub type Input = (u32, (u32, u32, u32, u32));

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::vending_change(i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::vending_change(i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("vending_change({}, {:?})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![(15, (10, 10, 10, 10)), (24, (0, 0, 1, 5))]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u32::MAX;
    let big = (m, m, m, m);
    vec![
        (0, (0, 0, 0, 0)),
        (0, big),
        (1, (0, 0, 0, 0)),
        (1, (1, 0, 0, 0)),
        (5, (4, 1, 0, 0)),
        (5, (5, 0, 0, 0)),
        (5, (4, 0, 0, 0)),
        (12, (12, 0, 0, 0)),
        (12, big),
        (15, big),
        (15, (3, 0, 1, 0)),
        (15, (3, 2, 1, 0)),
        (15, (0, 2, 1, 0)),
        (17, big),
        (24, big),
        (24, (0, 0, 2, 0)),
        (24, (0, 4, 1, 0)),
        (25, big),
        (25, (0, 0, 0, 0)),
        (25, (25, 0, 0, 0)),
        (25, (0, 5, 0, 1)),
        (30, big),
        (30, (0, 0, 0, 1)),
        (30, (0, 6, 0, 1)),
        (36, big),
        (36, (0, 0, 2, 5)),
        (37, big),
        (49, big),
        (50, (0, 0, 4, 2)),
        (60, (0, 4, 5, 2)),
        (60, (0, 0, 0, 2)),
        (72, (10, 10, 10, 1)),
        (100, (1, 1, 1, 1)),
        (100, (0, 0, 0, 4)),
        (100, (m, 0, 0, 0)),
        (100, (99, 0, 0, 0)),
        (399, big),
        (400, big),
        (400, (0, 0, 0, 15)),
        (400, (m, m, m, 0)),
        (400, (0, 0, 0, m)),
        (7, (m, 0, 0, 0)),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let amount = match rng.below(6) {
        0 => rng.below(8) as u32,
        1 => rng.below(401) as u32,
        2 => 12 * rng.below(10) as u32,
        3 => 25 * rng.below(8) as u32 + rng.below(3) as u32,
        _ => rng.below(80) as u32,
    };
    let kind = rng.below(5);
    let mut count = |rng: &mut Rng| -> u32 {
        match kind {
            0 => u32::MAX,
            1 => rng.below(3) as u32,
            2 => rng.below(12) as u32,
            3 => *rng.pick(&[0u32, 1, 2, 5, u32::MAX]),
            _ => 1 + rng.below(40) as u32,
        }
    };
    let stock = (count(rng), count(rng), count(rng), count(rng));
    (amount, stock)
}
