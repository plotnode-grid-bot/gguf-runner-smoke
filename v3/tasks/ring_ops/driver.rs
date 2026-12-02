pub type Input = (usize, String);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::ring_ops(i.0, &i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::ring_ops(i.0, &i.1))
}

pub fn show(i: &Input) -> String {
    format!("ring_ops({}, {:?})", i.0, i.1)
}

fn c(cap: usize, ops: &str) -> Input {
    (cap, ops.to_string())
}

pub fn public_examples() -> Vec<Input> {
    vec![c(2, "123<"), c(3, "1>>")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        c(0, ""),
        c(0, "   "),
        c(0, "1"),
        c(0, "<"),
        c(0, "*"),
        c(1, "12"),
        c(1, "1*"),
        c(1, "1*<"),
        c(2, "12*"),
        c(2, "12**<<"),
        c(3, "<"),
        c(3, ">"),
        c(3, "*"),
        c(3, "1<<"),
        c(3, "12>"),
        c(3, "123<<<"),
        c(3, "1 2·3"),
        c(3, "··<"),
        c(3, "é1"),
        c(3, "·x"),
        c(3, "1·2·3·x"),
        c(3, "12a"),
        c(3, "1\t2"),
        c(3, "1+2"),
        c(4, "9876543210"),
        c(4, "9876543210<<<<"),
        c(2, "5*<*<"),
        c(5, "1*>*"),
        c(usize::MAX, "123<"),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let cap = match rng.below(10) {
        0 => 0,
        1..=7 => rng.between(1, 4) as usize,
        _ => rng.between(5, 9) as usize,
    };
    let n = rng.below(17);
    let mut ops = String::new();
    let mut size: usize = 0;
    for _ in 0..n {
        // Mostly legal steps, chosen with the current size in mind, so many
        // runs get far before any error.
        let c = match rng.below(20) {
            0..=7 => (b'0' + rng.below(10) as u8) as char,
            8..=10 => '<',
            11 | 12 => '>',
            13..=15 => '*',
            16 | 17 => ' ',
            _ => '\u{b7}',
        };
        let c = if size == 0 && "<>*".contains(c) && rng.chance(3, 4) {
            (b'0' + rng.below(10) as u8) as char
        } else {
            c
        };
        match c {
            '0'..='9' | '*' => size = (size + 1).min(cap),
            '<' | '>' => size = size.saturating_sub(1),
            _ => {}
        }
        ops.push(c);
    }
    if rng.chance(1, 6) {
        let bad = *rng.pick(&['x', '\t', 'é', '+', '-', '€', 'a']);
        let mut chars: Vec<char> = ops.chars().collect();
        let k = rng.below(chars.len() as u64 + 1) as usize;
        chars.insert(k, bad);
        ops = chars.into_iter().collect();
    }
    (cap, ops)
}
