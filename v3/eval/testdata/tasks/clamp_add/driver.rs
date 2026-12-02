pub type Input = (i32, i32, i32, i32);

pub fn public_examples() -> Vec<Input> {
    vec![(5, 9, 0, 10), (1, 2, 0, 10)]
}

pub fn edge_cases() -> Vec<Input> {
    vec![(i32::MAX, 1, i32::MIN, i32::MAX), (0, 0, 5, -5), (i32::MIN, -1, -10, 10)]
}

fn small(rng: &mut Rng) -> i32 {
    rng.below(2001) as i32 - 1000
}

pub fn random_case(rng: &mut Rng) -> Input {
    if rng.chance(1, 10) {
        (*rng.pick(&[i32::MAX, i32::MIN]), small(rng), small(rng), small(rng))
    } else {
        (small(rng), small(rng), small(rng), small(rng))
    }
}

pub fn show(input: &Input) -> String {
    format!("{:?}", input)
}

#[cfg(feature = "runner")]
pub fn call_candidate(input: &Input) -> String {
    format!("{:?}", candidate::clamp_add(input.0, input.1, input.2, input.3))
}

#[cfg(feature = "judge")]
pub fn call_reference(input: &Input) -> String {
    format!("{:?}", reference::clamp_add(input.0, input.1, input.2, input.3))
}
