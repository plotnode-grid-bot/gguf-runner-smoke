pub type Input = (Vec<u8>, usize, usize, usize);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::rotate_outer_ring(&i.0, i.1, i.2, i.3))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::rotate_outer_ring(&i.0, i.1, i.2, i.3))
}

pub fn show(i: &Input) -> String {
    format!("rotate_outer_ring({:?}, {}, {}, {})", i.0, i.1, i.2, i.3)
}

pub fn public_examples() -> Vec<Input> {
    vec![((1..=9).collect(), 3, 3, 1), (vec![1, 2, 3, 4], 1, 4, 1)]
}

fn seq(n: usize) -> Vec<u8> {
    (0..n).map(|v| (v as u8).wrapping_mul(7).wrapping_add(1)).collect()
}

pub fn edge_cases() -> Vec<Input> {
    let u = usize::MAX;
    vec![
        (vec![], 0, 0, 0),
        (vec![], 0, 5, 3),
        (vec![], 4, 0, 3),
        (vec![], u, 0, 1),
        (vec![], 0, u, 1),
        (vec![1], 0, 0, 0),
        (vec![1], 1, 1, 0),
        (vec![1], 1, 1, 5),
        (vec![1, 2], 1, 2, 1),
        (vec![1, 2], 2, 1, 1),
        (seq(5), 1, 5, 2),
        (seq(5), 5, 1, 2),
        (seq(5), 1, 5, 5),
        (seq(5), 5, 1, 7),
        (seq(5), 1, 5, 0),
        (seq(4), 2, 2, 1),
        (seq(4), 2, 2, 3),
        (seq(4), 2, 2, 4),
        (seq(6), 2, 3, 1),
        (seq(6), 3, 2, 1),
        (seq(6), 2, 3, 2),
        (seq(9), 3, 3, 0),
        (seq(9), 3, 3, 8),
        (seq(9), 3, 3, 9),
        (seq(9), 3, 3, 3),
        (seq(12), 3, 4, 1),
        (seq(12), 4, 3, 1),
        (seq(12), 3, 4, 5),
        (seq(16), 4, 4, 1),
        (seq(16), 4, 4, 12),
        (seq(20), 4, 5, 7),
        (seq(25), 5, 5, 1),
        (seq(25), 5, 5, 16),
        (seq(25), 5, 5, u),
        (seq(30), 5, 6, u - 1),
        (seq(4), 1, 4, u),
        (seq(7), 7, 1, u),
        (seq(6), 2, 2, 1),
        (seq(6), 3, 3, 1),
        (seq(6), 1, 7, 1),
        (seq(4), 4, 0, 1),
        (seq(4), 0, 4, 1),
        (seq(4), 2, u / 2 + 2, 1),
        (seq(4), u, 2, 1),
        (seq(4), u / 2 + 1, 2, 1),
        (vec![], u / 2 + 1, 2, 1),
        (vec![], u, u, 1),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let shape = rng.below(8);
    let (mut rows, mut cols) = match shape {
        0 => (1, rng.below(7) as usize),
        1 => (rng.below(7) as usize, 1),
        2 => (2, 2 + rng.below(4) as usize),
        3 => (2 + rng.below(4) as usize, 2),
        _ => (2 + rng.below(5) as usize, 2 + rng.below(5) as usize),
    };
    if rng.chance(1, 20) {
        rows = 0;
    }
    if rng.chance(1, 20) {
        cols = 0;
    }
    let n = rows * cols;
    let ring = if rows <= 1 || cols <= 1 { n } else { 2 * (rows + cols) - 4 };
    let k = match rng.below(8) {
        0 => 0,
        1 => ring,
        2 => ring + 1,
        3 => usize::MAX - rng.below(3) as usize,
        4 => ring.saturating_sub(1),
        _ => rng.below(ring as u64 + 3) as usize,
    };
    let mut grid: Vec<u8> = (0..n).map(|_| rng.below(256) as u8).collect();
    match rng.below(14) {
        0 => grid.push(rng.below(256) as u8),
        1 => {
            grid.pop();
        }
        2 => {
            rows = usize::MAX / 2 + 1 + rng.below(3) as usize;
            cols = 2 + rng.below(2) as usize;
            grid.truncate(rng.below(4) as usize);
        }
        3 => {
            std::mem::swap(&mut rows, &mut cols);
        }
        _ => {}
    }
    (grid, rows, cols, k)
}
