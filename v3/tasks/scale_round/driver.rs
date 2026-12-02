pub type Input = (u64, u64, u64);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::scale_round(i.0, i.1, i.2))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::scale_round(i.0, i.1, i.2))
}

pub fn show(i: &Input) -> String {
    format!("scale_round({}, {}, {})", i.0, i.1, i.2)
}

pub fn public_examples() -> Vec<Input> {
    vec![(5, 1, 2), (7, 1, 2), (10, 1, 3)]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u64::MAX;
    vec![
        (0, 0, 0),
        (5, 5, 0),
        (m, m, 0),
        (0, 5, 3),
        (5, 0, 3),
        (1, 1, 2),
        (3, 1, 2),
        (2, 1, 2),
        (1, 1, 1),
        (9, 1, 2),
        (11, 1, 2),
        (1, 3, 2),
        (3, 3, 2),
        (5, 3, 2),
        (1, 1, 3),
        (2, 1, 3),
        (1, 2, 3),
        (4, 1, 3),
        (5, 1, 3),
        (3, 1, 4),
        (5, 1, 4),
        (6, 1, 4),
        (7, 1, 4),
        (5, 1, 5),
        (2, 1, 5),
        (3, 1, 5),
        (7, 1, 5),
        (1, 2, 5),
        (3, 2, 5),
        (4, 1, 5),
        (1, 5, 10),
        (3, 5, 10),
        (5, 5, 10),
        (7, 5, 10),
        (100, 1, 8),
        (12, 1, 8),
        (4, 1, 8),
        (m, 1, 1),
        (m, 1, 2),
        (m - 1, 1, 2),
        (m, 1, 3),
        (m, 2, 2),
        (m, 2, 3),
        (m, 3, 3),
        (m, 3, 2),
        (m, m, m),
        (m, m, m - 1),
        (m, m - 1, m),
        (1, m, 1),
        (1, m, 2),
        (2, m, 2),
        (3, m, 2),
        (m, m, 1),
        (m, 0, 1),
        (0, m, 1),
        (1, 1, m),
        (m, 1, m),
        (m - 1, 1, m),
        (1u64 << 63, 2, 2),
        (1u64 << 63, 2, 1),
        (1u64 << 63, 1, 2),
        (1u64 << 63, 1, 1u64 << 63),
        ((1u64 << 63) + 1, 1, 2),
        (4_294_967_296, 4_294_967_296, 1),
        (4_294_967_295, 4_294_967_297, 1),
        (4_294_967_296, 4_294_967_296, 2),
        (4_294_967_296, 4_294_967_297, 2),
        // Exact value is 2^64 - 1/2 and rounds (to even) up to 2^64: None.
        (253_921, 145_295_143_558_111, 2),
        // Exact value is 2^64 - 3/2, a tie whose even neighbour is 2^64 - 2: fits.
        (11_272_057, 3_273_004_044_197, 2),
        // Exact value is 2^64 - 1/4 and rounds up to 2^64: None.
        (123_085_172_783_097, 599_479, 4),
    ]
}

fn big(rng: &mut Rng) -> u64 {
    match rng.below(5) {
        0 => u64::MAX - rng.below(4),
        1 => 1u64 << rng.between(32, 63),
        2 => rng.next_u64(),
        3 => rng.next_u64() >> rng.below(64),
        _ => (1u64 << 32) + rng.between(0, 3) - 1,
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let m = u64::MAX;
    match rng.below(9) {
        0 => (rng.below(40), rng.below(9), rng.below(9)),
        1 => {
            // Exact ties: den = 2h, value = h * a, num = b, with a * b odd.
            let h = if rng.chance(1, 2) { rng.between(1, 9) } else { rng.between(1, 1 << 30) };
            let a = rng.between(0, 1 << 16) | 1;
            let b = rng.between(0, 1 << 16) | 1;
            (h * a, b, 2 * h)
        }
        2 => {
            // value = k * den + den / 2 with num 1, den even.
            let den = rng.between(1, 1 << 31) * 2;
            let k = rng.below(1 << 20);
            (k * den + den / 2, 1, den)
        }
        3 => (big(rng), rng.between(1, 4), rng.between(1, 4)),
        4 => {
            // Ratio close to 1 with a huge value.
            let den = rng.between(1, 1 << 20);
            let num = den.saturating_add(rng.below(3)).saturating_sub(rng.below(3));
            (m - rng.below(5), num, den)
        }
        5 => (big(rng), big(rng), big(rng)),
        6 => {
            let den = big(rng).max(1);
            let num = den - rng.below(den.min(3));
            (big(rng), num, den)
        }
        7 => (rng.next_u64() >> rng.below(64), rng.next_u64() >> rng.below(64), rng.below(70)),
        _ => {
            // Near ties with an odd denominator.
            let den = rng.below(40) * 2 + 1;
            (rng.below(1000), rng.below(1000), den)
        }
    }
}
