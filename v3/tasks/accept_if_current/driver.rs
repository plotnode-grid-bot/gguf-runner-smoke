pub type Input = (u64, u64);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::accept_if_current(i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::accept_if_current(i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("accept_if_current({}, {})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![(4, 4), (4, 3)]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u64::MAX;
    vec![
        (0, 0),
        (0, 1),
        (1, 0),
        (5, 6),
        (m, m),
        (m - 1, m - 1),
        (m, m - 1),
        (m - 1, m),
        (m, 0),
        (0, m),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let m = u64::MAX;
    let current = match rng.below(4) {
        0 => rng.below(4),
        1 => m - rng.below(3),
        2 => rng.below(1000),
        _ => rng.next_u64(),
    };
    let base = match rng.below(6) {
        0 | 1 | 2 => current,
        3 => current.wrapping_add(1),
        4 => current.wrapping_sub(1),
        _ => rng.next_u64() >> rng.below(64),
    };
    (current, base)
}
