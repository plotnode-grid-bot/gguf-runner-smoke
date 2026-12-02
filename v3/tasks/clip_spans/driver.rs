pub type Input = (Vec<(u32, u32)>, u32);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::clip_spans(&i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::clip_spans(&i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("clip_spans({:?}, {})", i.0, i.1)
}

fn case(spans: &[(u32, u32)], limit: u32) -> Input {
    (spans.to_vec(), limit)
}

pub fn public_examples() -> Vec<Input> {
    vec![case(&[(1, 3), (4, 6)], 10), case(&[(1, 3), (3, 5)], 10)]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u32::MAX;
    vec![
        case(&[], 10),
        case(&[], 0),
        case(&[(2, 4), (5, 9)], 20),
        case(&[(2, 4), (4, 9)], 20),
        case(&[(8, 2), (1, 1)], 10),
        case(&[(7, 3)], 10),
        case(&[(9, 12), (11, 14), (0, 0)], 10),
        case(&[(10, 10)], 10),
        case(&[(10, 15)], 10),
        case(&[(11, 15)], 10),
        case(&[(5, 7), (1, 4), (4, 5)], 20),
        case(&[(2, 2), (1, 6)], 10),
        case(&[(1, 6), (2, 3)], 10),
        case(&[(1, 9), (2, 3), (4, 5)], 10),
        case(&[(1, 2), (1, 2)], 10),
        case(&[(0, 5), (1, 1)], 0),
        case(&[(0, 0), (1, 1)], 5),
        case(&[(3, 4), (0, 1)], 5),
        case(&[(0, m)], m),
        case(&[(m, m), (0, m - 1)], m),
        case(&[(m - 1, m - 1), (m, m)], m),
        case(&[(m - 2, m), (m, m)], m - 1),
        case(&[(5, 6), (1, 3), (3, 4)], 10),
        case(&[(1, 5), (2, 8), (8, 9), (11, 12)], 11),
        case(&[(4, 4), (3, 5), (5, 5)], 4),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let m = u32::MAX;
    let high = rng.chance(1, 8);
    let base: u32 = if high { m - 12 } else { 0 };
    let limit = if high && rng.chance(1, 2) {
        m - rng.below(2) as u32
    } else {
        base + rng.below(13) as u32
    };
    let n = rng.below(7) as usize;
    let mut spans: Vec<(u32, u32)> = Vec::new();
    for _ in 0..n {
        let span = if let (Some(&(plo, phi)), true) = (spans.last(), rng.chance(1, 2)) {
            // Relate to the previous range: share an end, touch, overlap, nest or repeat.
            match rng.below(5) {
                0 => (phi, phi.saturating_add(rng.below(4) as u32)),
                1 => (phi.saturating_add(1), phi.saturating_add(1 + rng.below(3) as u32)),
                2 => (plo.saturating_add(rng.below(3) as u32), phi.saturating_add(rng.below(3) as u32)),
                3 => (plo, plo),
                _ => (plo, phi),
            }
        } else {
            let lo = base + rng.below(13) as u32;
            let hi = if rng.chance(1, 7) {
                lo.saturating_sub(1 + rng.below(3) as u32)
            } else {
                lo.saturating_add(rng.below(5) as u32)
            };
            (lo, hi)
        };
        spans.push(span);
    }
    if n > 2 && rng.chance(1, 2) {
        // Shuffle so the input is not already sorted.
        for k in (1..spans.len()).rev() {
            let j = rng.below(k as u64 + 1) as usize;
            spans.swap(k, j);
        }
    }
    (spans, limit)
}
