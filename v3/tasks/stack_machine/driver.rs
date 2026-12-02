pub type Input = Vec<(u8, u32)>;

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::stack_machine(i))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::stack_machine(i))
}

pub fn show(i: &Input) -> String {
    format!("stack_machine({:?})", i)
}

pub fn public_examples() -> Vec<Input> {
    vec![vec![(0, 2), (0, 3), (4, 0), (2, 0)], vec![(0, 1), (3, 0)]]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u32::MAX;
    let pushes = |k: usize| -> Vec<(u8, u32)> { (0..k).map(|x| (0u8, x as u32 + 1)).collect() };
    let mut full = pushes(8);
    let mut over = pushes(9);
    let mut dup_full = pushes(8);
    dup_full.push((2, 0));
    let mut dup_seven = pushes(7);
    dup_seven.push((2, 0));
    let mut pop_then = pushes(9);
    pop_then.insert(8, (1, 0));
    let mut full_pop_push = pushes(8);
    full_pop_push.push((1, 0));
    full_pop_push.push((0, 99));
    let mut add_full = pushes(8);
    add_full.push((4, 0));
    add_full.push((0, 50));
    full.push((3, 0));
    over.clear();
    over.extend(pushes(9));
    vec![
        vec![],
        vec![(0, 0)],
        vec![(1, 0)],
        vec![(2, 0)],
        vec![(3, 0)],
        vec![(4, 0)],
        vec![(0, 5), (1, 7)],
        vec![(0, 5), (1, 0), (1, 0)],
        vec![(0, 5), (2, 9)],
        vec![(0, 5), (4, 0)],
        vec![(0, 1), (0, 2), (3, 7)],
        vec![(0, 1), (0, 2), (3, 0), (1, 0)],
        vec![(0, 1), (0, 2), (4, 3)],
        vec![(0, 1), (0, 2), (0, 3), (4, 0), (3, 0)],
        vec![(5, 0)],
        vec![(255, 1)],
        vec![(0, 1), (9, 0), (0, 2)],
        vec![(0, m), (0, 0), (4, 0)],
        vec![(0, m), (0, 1), (4, 0)],
        vec![(0, m - 1), (0, 1), (4, 0)],
        vec![(0, m), (2, 0), (4, 0)],
        vec![(0, m), (0, m), (4, 0)],
        vec![(0, m), (1, 0), (4, 0)],
        vec![(0, 1), (0, m), (1, 0), (0, 2), (4, 0)],
        full,
        over,
        dup_full,
        dup_seven,
        pop_then,
        full_pop_push,
        add_full,
        vec![(0, 1), (0, 2), (4, 0), (4, 0), (0, 3)],
        vec![(0, 4), (2, 0), (2, 0), (4, 0), (4, 0)],
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = match rng.below(8) {
        0 => 0,
        1 => rng.below(4) as usize,
        2 => 8 + rng.below(8) as usize,
        _ => 1 + rng.below(12) as usize,
    };
    let heavy_push = rng.chance(1, 3);
    let mut prog = Vec::new();
    let mut depth: i64 = 0;
    for _ in 0..n {
        let op: u8 = if heavy_push && rng.chance(1, 2) {
            if rng.chance(1, 2) { 0 } else { 2 }
        } else if rng.chance(1, 40) {
            *rng.pick(&[5u8, 6, 200, 255])
        } else if depth < 2 && rng.chance(3, 4) {
            0
        } else {
            rng.below(5) as u8
        };
        let v = match rng.below(6) {
            0 => u32::MAX,
            1 => u32::MAX - rng.below(3) as u32,
            2 => 0,
            _ => rng.below(10) as u32,
        };
        match op {
            0 | 2 => depth += 1,
            1 => depth -= 1,
            4 => depth -= 1,
            _ => {}
        }
        prog.push((op, v));
    }
    prog
}
