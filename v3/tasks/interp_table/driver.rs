pub type Input = (Vec<(i64, i64)>, i64);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::interp_table(&i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::interp_table(&i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("interp_table({:?}, {})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![
        (vec![(0, 0), (10, 100)], 5),
        (vec![(0, 0), (4, 1)], 2),
        (vec![(0, 0), (4, -1)], 2),
        (vec![(0, 5), (0, 9)], 3),
    ]
}

pub fn edge_cases() -> Vec<Input> {
    let (lo, hi) = (i64::MIN, i64::MAX);
    vec![
        (vec![], 0),
        (vec![], hi),
        (vec![(5, 7)], 0),
        (vec![(5, 7)], 5),
        (vec![(5, 7)], 9),
        (vec![(5, 7)], lo),
        (vec![(5, 7)], hi),
        (vec![(lo, lo)], 0),
        (vec![(hi, hi)], 0),
        (vec![(0, 0), (10, 10)], -1),
        (vec![(0, 0), (10, 10)], 0),
        (vec![(0, 0), (10, 10)], 1),
        (vec![(0, 0), (10, 10)], 9),
        (vec![(0, 0), (10, 10)], 10),
        (vec![(0, 0), (10, 10)], 11),
        (vec![(0, 0), (1, 1)], 0),
        (vec![(0, 0), (2, 1)], 1),
        (vec![(0, 0), (2, -1)], 1),
        (vec![(0, 0), (2, 3)], 1),
        (vec![(0, 0), (2, -3)], 1),
        (vec![(0, 0), (2, 5)], 1),
        (vec![(0, 0), (2, -5)], 1),
        (vec![(0, 0), (3, 1)], 1),
        (vec![(0, 0), (3, 1)], 2),
        (vec![(0, 0), (3, -1)], 1),
        (vec![(0, 0), (3, -1)], 2),
        (vec![(0, 0), (3, 2)], 1),
        (vec![(0, 0), (3, -2)], 1),
        (vec![(0, 0), (3, -2)], 2),
        (vec![(-10, -10), (-6, -9)], -8),
        (vec![(-10, 10), (-6, 9)], -8),
        (vec![(0, 10), (4, 0)], 2),
        (vec![(0, 10), (4, 0)], 1),
        (vec![(0, 10), (4, 0)], 3),
        (vec![(0, 0), (10, 10), (20, 0)], 5),
        (vec![(0, 0), (10, 10), (20, 0)], 10),
        (vec![(0, 0), (10, 10), (20, 0)], 15),
        (vec![(0, 0), (10, 10), (20, 0)], 19),
        (vec![(0, 0), (10, 10), (20, 0)], 20),
        (vec![(0, 0), (10, 10), (20, 0)], 100),
        (vec![(0, 0), (10, 10), (10, 20)], 5),
        (vec![(0, 0), (10, 10), (10, 20)], 10),
        (vec![(0, 0), (10, 10), (10, 20)], 100),
        (vec![(0, 0), (10, 10), (10, 20)], -100),
        (vec![(0, 0), (10, 10), (9, 20)], 5),
        (vec![(0, 0), (10, 10), (9, 20)], 100),
        (vec![(5, 5), (0, 0)], 3),
        (vec![(5, 5), (0, 0)], -3),
        (vec![(5, 5), (0, 0)], 30),
        (vec![(5, 5), (5, 5)], 5),
        (vec![(1, 1), (2, 2), (3, 3), (3, 4)], 0),
        (vec![(1, 1), (2, 2), (4, 3), (3, 4)], 100),
        (vec![(1, 1), (3, 3), (2, 2), (4, 4)], 0),
        (vec![(1, 1), (0, 0), (2, 2), (3, 3)], 2),
        (vec![(0, 0), (1, 1), (2, 2), (3, 3), (4, 4), (3, 5)], 1),
        (vec![(lo, lo), (hi, hi)], 0),
        (vec![(lo, lo), (hi, hi)], -1),
        (vec![(lo, lo), (hi, hi)], 1),
        (vec![(lo, hi), (hi, lo)], 0),
        (vec![(lo, hi), (hi, lo)], -1),
        (vec![(lo, hi), (hi, lo)], 1),
        (vec![(lo, hi), (hi, lo)], lo),
        (vec![(lo, hi), (hi, lo)], hi),
        (vec![(lo, hi), (hi, lo)], hi - 1),
        (vec![(lo, hi), (hi, lo)], lo + 1),
        (vec![(lo, lo), (hi, hi)], hi - 1),
        (vec![(lo, lo), (hi, hi)], lo + 1),
        (vec![(0, lo), (1 << 62, hi)], 1 << 61),
        (vec![(0, lo), (1 << 62, hi)], (1 << 61) + 1),
        (vec![(0, hi), (1 << 62, lo)], 1 << 61),
        (vec![(0, hi), (2, lo)], 1),
        (vec![(0, lo), (2, hi)], 1),
        (vec![(0, lo), (2, hi - 1)], 1),
        (vec![(0, hi), (4, lo)], 1),
        (vec![(0, hi), (4, lo)], 3),
        (vec![(lo, 0), (lo + 1, 1)], lo),
        (vec![(lo, 0), (lo + 1, 1)], lo + 1),
        (vec![(hi - 1, 0), (hi, 1)], hi - 1),
        (vec![(hi - 1, 0), (hi, 1)], hi),
        (vec![(lo, lo), (0, 0), (hi, hi)], -5),
        (vec![(lo, lo), (0, 0), (hi, hi)], 5),
        (vec![(lo, lo), (0, 0), (hi, 1)], 5),
        (vec![(0, 0), (4_000_000_000, 4_000_000_000), (8_000_000_000, 0)], 6_000_000_000),
        (vec![(0, 0), (3_000_000_000, 3_000_000_000)], 1_500_000_000),
        (vec![(0, 0), (3_000_000_000, 3_000_000_001)], 1_500_000_000),
    ]
}

fn coord(rng: &mut Rng) -> i64 {
    match rng.below(7) {
        0 => rng.between_i64(-6, 6),
        1 => i64::MAX - rng.below(4) as i64,
        2 => i64::MIN + rng.below(4) as i64,
        3 => (rng.next_u64() as i64) >> rng.below(64),
        4 => rng.between_i64(-1000, 1000),
        5 => *rng.pick(&[1i64 << 62, -(1i64 << 62), 1 << 40, -(1 << 40), 1 << 31]),
        _ => rng.between_i64(-40, 40),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = match rng.below(8) {
        0 => 0,
        1 => 1,
        2 | 3 => 2,
        _ => rng.between(3, 6) as usize,
    };
    let wide = rng.chance(1, 3);
    // Strictly increasing x values.
    let mut xs: Vec<i64> = Vec::new();
    let mut cur: i128 = if wide { coord(rng) as i128 } else { rng.between_i64(-30, 30) as i128 };
    for _ in 0..n {
        xs.push(cur.clamp(i64::MIN as i128, i64::MAX as i128) as i64);
        let gap: i128 = if wide { (coord(rng) as i128).abs().max(1) } else { rng.between(1, 9) as i128 };
        cur += gap;
    }
    xs.dedup();
    let mut pts: Vec<(i64, i64)> = xs
        .iter()
        .map(|&x| (x, if wide { coord(rng) } else { rng.between_i64(-12, 12) }))
        .collect();
    // Sometimes break the order: duplicate, swap or reverse.
    if pts.len() >= 2 && rng.chance(1, 4) {
        let i = rng.below(pts.len() as u64 - 1) as usize;
        match rng.below(3) {
            0 => pts[i + 1].0 = pts[i].0,
            1 => pts.swap(i, i + 1),
            _ => pts[i + 1].0 = pts[i].0.saturating_sub(rng.below(3) as i64),
        }
    }
    let x = match rng.below(7) {
        0 => coord(rng),
        1 if !pts.is_empty() => pts[rng.below(pts.len() as u64) as usize].0,
        2 if pts.len() >= 2 => {
            // Exactly half way along a segment when the gap is even.
            let i = rng.below(pts.len() as u64 - 1) as usize;
            let (a, b) = (pts[i].0 as i128, pts[i + 1].0 as i128);
            ((a + b).div_euclid(2)) as i64
        }
        3 if !pts.is_empty() => {
            let p = pts[rng.below(pts.len() as u64) as usize].0;
            p.saturating_add(rng.between_i64(-1, 1))
        }
        4 if pts.len() >= 2 => {
            let i = rng.below(pts.len() as u64 - 1) as usize;
            let (a, b) = (pts[i].0 as i128, pts[i + 1].0 as i128);
            (a + (b - a) * rng.between(0, 4) as i128 / 4) as i64
        }
        _ => rng.between_i64(-40, 60),
    };
    (pts, x)
}
