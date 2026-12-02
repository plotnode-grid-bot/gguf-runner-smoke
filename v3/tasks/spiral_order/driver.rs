pub type Input = (Vec<i32>, usize, usize);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::spiral_order(&i.0, i.1, i.2))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::spiral_order(&i.0, i.1, i.2))
}

pub fn show(i: &Input) -> String {
    format!("spiral_order({:?}, {}, {})", i.0, i.1, i.2)
}

fn seq(n: usize) -> Vec<i32> {
    (1..=n as i32).collect()
}

pub fn public_examples() -> Vec<Input> {
    vec![(seq(6), 2, 3), (vec![1, 2, 3], 2, 2)]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        (vec![], 0, 0),
        (vec![], 0, 3),
        (vec![], 3, 0),
        (vec![1], 0, 1),
        (vec![1], 1, 0),
        (vec![], 1, 1),
        (vec![9], 1, 1),
        (seq(4), 1, 4),
        (seq(4), 4, 1),
        (seq(1), 1, 1),
        (seq(2), 1, 2),
        (seq(2), 2, 1),
        (seq(4), 2, 2),
        (seq(9), 3, 3),
        (seq(12), 3, 4),
        (seq(12), 4, 3),
        (seq(8), 2, 4),
        (seq(8), 4, 2),
        (seq(5), 1, 5),
        (seq(5), 5, 1),
        (seq(16), 4, 4),
        (seq(20), 4, 5),
        (seq(20), 5, 4),
        (seq(25), 5, 5),
        (seq(6), 3, 3),
        (seq(6), 6, 6),
        (seq(6), 2, 2),
        (seq(6), 1, 7),
        (vec![1, 2, 3], usize::MAX, 2),
        (vec![1, 2, 3], 2, usize::MAX),
        (vec![], usize::MAX, usize::MAX),
        (vec![], usize::MAX, 0),
        (vec![i32::MIN, i32::MAX, 0, -1], 2, 2),
        (vec![7, 7, 7, 7, 7, 7], 3, 2),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let dim = |rng: &mut Rng| -> usize {
        match rng.below(10) {
            0 => 1,
            1 => 1 + rng.below(2) as usize,
            _ => 1 + rng.below(6) as usize,
        }
    };
    let mut rows = dim(rng);
    let mut cols = dim(rng);
    let mut len = rows * cols;
    match rng.below(16) {
        0 => rows = 0,
        1 => cols = 0,
        2 => len = (len + 1 + rng.below(2) as usize).min(40),
        3 => len = len.saturating_sub(1 + rng.below(2) as usize),
        4 => {
            rows = usize::MAX - rng.below(2) as usize;
            len = rng.below(5) as usize;
            if rng.chance(1, 2) {
                cols = 2 + rng.below(3) as usize;
            }
        }
        5 => {
            cols = usize::MAX / 2 + 1 + rng.below(2) as usize;
            rows = 2;
            len = rng.below(4) as usize;
        }
        _ => {}
    }
    let grid: Vec<i32> = (0..len)
        .map(|k| match rng.below(12) {
            0 => i32::MIN,
            1 => i32::MAX,
            _ => k as i32,
        })
        .collect();
    (grid, rows, cols)
}
