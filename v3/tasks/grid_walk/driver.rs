pub type Input = (u32, u32, Vec<(u32, u32)>, u32, u32, String);

macro_rules! call {
    ($krate:ident, $i:expr) => {{
        let i = $i;
        format!("{:?}", $krate::grid_walk(i.0, i.1, &i.2, i.3, i.4, &i.5))
    }};
}

#[cfg(feature = "runner")]
pub fn call_candidate(input: &Input) -> String {
    call!(candidate, input)
}

#[cfg(feature = "judge")]
pub fn call_reference(input: &Input) -> String {
    call!(reference, input)
}

pub fn show(i: &Input) -> String {
    format!("grid_walk({}, {}, {:?}, {}, {}, {:?})", i.0, i.1, i.2, i.3, i.4, i.5)
}

fn case(w: u32, h: u32, blocked: &[(u32, u32)], x: u32, y: u32, moves: &str) -> Input {
    (w, h, blocked.to_vec(), x, y, moves.to_string())
}

pub fn public_examples() -> Vec<Input> {
    vec![case(3, 2, &[], 0, 0, "NE"), case(2, 2, &[], 1, 1, "N")]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u32::MAX;
    vec![
        case(0, 3, &[], 0, 0, ""),
        case(3, 0, &[], 0, 0, ""),
        case(1, 1, &[], 0, 0, ""),
        case(1, 1, &[(0, 0)], 0, 0, ""),
        case(4, 4, &[(2, 2), (2, 2)], 2, 2, ""),
        case(3, 3, &[], 1, 0, "S"),
        case(3, 3, &[], 0, 1, "W"),
        case(3, 3, &[], 3, 0, ""),
        case(3, 3, &[], 0, 3, ""),
        case(3, 3, &[], 2, 2, "E"),
        case(3, 3, &[], 2, 2, "N"),
        case(3, 3, &[], 0, 0, "n"),
        case(3, 3, &[], 0, 0, "N "),
        case(3, 3, &[], 0, 0, "NEx"),
        case(3, 3, &[(1, 0)], 0, 0, "EN"),
        case(3, 3, &[(1, 0)], 0, 0, "NES"),
        case(3, 3, &[(1, 1)], 0, 0, "ENW"),
        case(3, 3, &[(1, 1)], 0, 0, "NEES"),
        case(3, 3, &[(5, 5), (3, 0)], 2, 0, "W"),
        case(2, 2, &[], 0, 0, "NESW"),
        case(2, 2, &[], 1, 1, "SWNE"),
        case(m, m, &[], m - 1, m - 1, "E"),
        case(m, m, &[], m - 2, m - 2, "EN"),
        case(m, 1, &[], m - 1, 0, ""),
        case(1, 5, &[], 0, 0, "NNNNS"),
        case(1, 5, &[], 0, 0, "NNNNN"),
        case(5, 1, &[(4, 0)], 0, 0, "EEEE"),
        case(5, 1, &[(4, 0)], 0, 0, "EEE"),
        case(4, 4, &[], 1, 1, "\u{e9}"),
        case(4, 4, &[], 1, 1, "SS"),
    ]
}

const BAD: &[char] = &['n', 's', 'e', 'w', ' ', 'X', '\n', '\u{e9}', '0'];

fn step(x: u32, y: u32, c: char) -> Option<(u32, u32)> {
    match c {
        'N' => Some((x, y.checked_add(1)?)),
        'S' => Some((x, y.checked_sub(1)?)),
        'E' => Some((x.checked_add(1)?, y)),
        _ => Some((x.checked_sub(1)?, y)),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let m = u32::MAX;
    let big = rng.chance(1, 10);
    let (w, h) = if big {
        (m - rng.below(2) as u32, m - rng.below(2) as u32)
    } else {
        let w = if rng.chance(1, 30) { 0 } else { rng.between(1, 7) as u32 };
        let h = if rng.chance(1, 30) { 0 } else { rng.between(1, 7) as u32 };
        (w, h)
    };
    let (mut x, mut y);
    if big {
        x = if rng.chance(1, 2) { w.saturating_sub(rng.below(3) as u32 + 1) } else { rng.below(3) as u32 };
        y = if rng.chance(1, 2) { h.saturating_sub(rng.below(3) as u32 + 1) } else { rng.below(3) as u32 };
    } else {
        x = rng.below(w.max(1) as u64) as u32;
        y = rng.below(h.max(1) as u64) as u32;
    }
    if rng.chance(1, 20) {
        // Start just outside the board.
        if rng.chance(1, 2) {
            x = w;
        } else {
            y = h;
        }
    }
    // A walk that mostly stays on the board, so many cases end in Some.
    let n_moves = rng.below(8) as usize;
    let mut moves = Vec::new();
    let mut path = vec![(x, y)];
    let (mut cx, mut cy) = (x, y);
    for _ in 0..n_moves {
        let dirs = ['N', 'S', 'E', 'W'];
        let mut c = *rng.pick(&dirs);
        if !rng.chance(1, 6) {
            for _ in 0..8 {
                match step(cx, cy, c) {
                    Some((nx, ny)) if nx < w && ny < h => break,
                    _ => c = *rng.pick(&dirs),
                }
            }
        }
        moves.push(c);
        if let Some((nx, ny)) = step(cx, cy, c) {
            cx = nx;
            cy = ny;
            path.push((cx, cy));
        }
    }
    if rng.chance(1, 7) {
        // One character that is not allowed; lowercase is the most tempting.
        let pos = rng.below(moves.len() as u64 + 1) as usize;
        let bad = if rng.chance(1, 2) {
            *rng.pick(&['n', 's', 'e', 'w'])
        } else {
            *rng.pick(BAD)
        };
        moves.insert(pos, bad);
    }
    let moves: String = moves.into_iter().collect();
    let mut blocked = Vec::new();
    let n_blocked = rng.below(3) as usize;
    for _ in 0..n_blocked {
        let cell = if rng.chance(1, 5) && path.len() > 1 {
            // On the path: inside the walk or at its end.
            *rng.pick(&path[1..])
        } else if rng.chance(1, 6) {
            // Outside the board: must not matter.
            (w.saturating_add(rng.below(2) as u32), rng.below(h as u64 + 1) as u32)
        } else if big {
            let dx = rng.below(5) as i64 - 2;
            let dy = rng.below(5) as i64 - 2;
            (
                (x as i64 + dx).clamp(0, m as i64) as u32,
                (y as i64 + dy).clamp(0, m as i64) as u32,
            )
        } else {
            (rng.below(w.max(1) as u64) as u32, rng.below(h.max(1) as u64) as u32)
        };
        blocked.push(cell);
        if rng.chance(1, 6) {
            blocked.push(cell);
        }
    }
    if rng.chance(1, 25) {
        blocked.push((x, y));
    }
    (w, h, blocked, x, y, moves)
}
