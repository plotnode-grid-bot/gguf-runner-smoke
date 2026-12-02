pub type Input = (u32, Vec<(u8, u32)>);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::undo_redo(i.0, &i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::undo_redo(i.0, &i.1))
}

pub fn show(i: &Input) -> String {
    format!("undo_redo({}, {:?})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![
        (0, vec![(0, 5), (0, 6), (1, 0), (1, 0), (2, 0)]),
        (1, vec![(0, 2), (1, 0), (0, 3), (2, 0)]),
    ]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u32::MAX;
    vec![
        (7, vec![]),
        (7, vec![(1, 0)]),
        (7, vec![(2, 0)]),
        (7, vec![(0, 9)]),
        (7, vec![(0, 9), (1, 0)]),
        (7, vec![(0, 9), (1, 0), (2, 0)]),
        (7, vec![(0, 9), (1, 0), (2, 0), (2, 0)]),
        (7, vec![(0, 9), (1, 0), (1, 0)]),
        (7, vec![(0, 7), (1, 0), (0, 7), (1, 0)]),
        (7, vec![(0, 7), (0, 7), (1, 0), (1, 0), (1, 0)]),
        (0, vec![(0, 1), (0, 2), (0, 3), (1, 0), (1, 0), (1, 0), (1, 0)]),
        (0, vec![(0, 1), (0, 2), (0, 3), (0, 4), (1, 0), (1, 0), (1, 0), (1, 0), (1, 0)]),
        (0, vec![(0, 1), (0, 2), (0, 3), (0, 4), (1, 0), (1, 0), (1, 0), (1, 0), (2, 0), (2, 0), (2, 0), (2, 0), (2, 0)]),
        (0, vec![(0, 1), (0, 2), (0, 3), (1, 0), (1, 0), (1, 0), (2, 0), (2, 0), (2, 0), (1, 0), (1, 0), (1, 0), (1, 0)]),
        (0, vec![(0, 1), (0, 2), (0, 3), (1, 0), (1, 0), (2, 0), (0, 8), (2, 0), (1, 0), (1, 0), (1, 0), (1, 0)]),
        (0, vec![(0, 1), (0, 2), (1, 0), (1, 0), (0, 5), (1, 0), (2, 0), (2, 0)]),
        (0, vec![(0, 1), (1, 0), (2, 0), (0, 2), (1, 0), (2, 0)]),
        (0, vec![(0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (1, 0), (1, 0), (1, 0), (1, 0)]),
        (0, vec![(0, 1), (0, 2), (1, 0), (1, 0), (2, 0), (2, 0), (1, 0), (1, 0)]),
        (4, vec![(3, 9), (0, 5), (3, 1), (1, 0)]),
        (4, vec![(0, 5), (200, 3), (1, 0), (4, 0), (2, 0)]),
        (4, vec![(0, 5), (1, 0), (255, 0), (2, 0)]),
        (m, vec![(0, 0), (1, 0), (0, m), (1, 0), (2, 0)]),
        (0, vec![(0, m), (1, 0), (2, 0), (0, m), (1, 0)]),
        (3, vec![(0, 4), (1, 7), (1, 8), (2, 9)]),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let start = match rng.below(5) {
        0 => 0,
        1 => u32::MAX,
        _ => rng.below(4) as u32,
    };
    let n = match rng.below(8) {
        0 => 0,
        1 => 1 + rng.below(2) as usize,
        2 => 10 + rng.below(8) as usize,
        _ => 3 + rng.below(8) as usize,
    };
    // Mode picks how often each op appears so long undo and redo chains happen.
    let mode = rng.below(4);
    let mut log = Vec::new();
    for _ in 0..n {
        let r = rng.below(100);
        let op: u8 = if r < 2 {
            *rng.pick(&[3u8, 4, 100, 255])
        } else {
            match mode {
                0 => [0, 0, 1, 2][rng.below(4) as usize],
                1 => [0, 1, 1, 2][rng.below(4) as usize],
                2 => [0, 0, 0, 1, 1, 1, 2][rng.below(7) as usize],
                _ => rng.below(3) as u8,
            }
        };
        let v = match rng.below(8) {
            0 => u32::MAX,
            1 => start,
            _ => rng.below(6) as u32,
        };
        log.push((op, v));
    }
    (start, log)
}
