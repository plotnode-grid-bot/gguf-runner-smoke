pub type Input = (Vec<u8>,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::fnv1a64_hex(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::fnv1a64_hex(&i.0))
}

pub fn show(i: &Input) -> String {
    match std::str::from_utf8(&i.0) {
        Ok(s) if s.chars().all(|c| c.is_ascii_graphic() || c == ' ') => format!("fnv1a64_hex(b{:?})", s),
        _ => format!("fnv1a64_hex(&{:?})", i.0),
    }
}

pub fn public_examples() -> Vec<Input> {
    vec![(b"".to_vec(),), (b"a".to_vec(),)]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        (vec![0],),
        (vec![0, 0],),
        (vec![0, 1],),
        (vec![0x80],),
        (vec![0xff],),
        (vec![0xff, 0x80, 0x7f],),
        (b"b".to_vec(),),
        (b"hello".to_vec(),),
        (b"0|0|x".to_vec(),),
        (b"The quick brown fox jumps over the lazy dog".to_vec(),),
        ((0u8..=255).collect(),),
        (vec![0xaa; 64],),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let len = match rng.below(4) {
        0 => rng.below(3) as usize,
        1 | 2 => rng.below(12) as usize,
        _ => rng.below(80) as usize,
    };
    let high = rng.chance(1, 2);
    let mut data = Vec::with_capacity(len);
    for _ in 0..len {
        let b = if high && rng.chance(1, 2) {
            0x80 + rng.below(128) as u8
        } else if rng.chance(1, 8) {
            rng.below(4) as u8
        } else {
            b' ' + rng.below(95) as u8
        };
        data.push(b);
    }
    (data,)
}
