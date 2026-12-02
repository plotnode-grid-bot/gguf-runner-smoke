pub type Input = (Vec<u8>,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::crc8_bits(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::crc8_bits(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("crc8_bits({:02x?})", i.0)
}

pub fn public_examples() -> Vec<Input> {
    vec![(vec![0x01],), (vec![0x01, 0xFF, 0x02],), (vec![0x01, 0xFF],)]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        (vec![],),
        (vec![0],),
        (vec![0, 0],),
        (vec![0xFF],),
        (vec![0xFF, 0xFF],),
        (vec![0xFF, 0],),
        (vec![0, 0xFF],),
        (vec![0, 0xFF, 0],),
        (vec![0x5A],),
        (vec![0x80],),
        (vec![0x7F],),
        (vec![1, 2, 3],),
        (vec![3, 2, 1],),
        (vec![0x31, 0x32, 0x33, 0x34, 0x35, 0x36, 0x37, 0x38, 0x39],),
        (vec![0xFE, 0xFF, 0xFE],),
        (vec![0xFE, 0xFE, 0xFE],),
        (vec![0x12, 0xFF, 0xFF, 0xFF],),
        (vec![0x12, 0x34, 0xFF, 0x56],),
        (vec![0xD6],),
        (vec![0x3C],),
        (vec![0xA5; 16],),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let len = match rng.below(6) {
        0 => 0,
        1 => 1,
        2 => rng.between(2, 4) as usize,
        _ => rng.between(1, 24) as usize,
    };
    let mut v: Vec<u8> = (0..len)
        .map(|_| match rng.below(6) {
            0 => 0,
            1 => 0xFF,
            2 => *rng.pick(&[0x80u8, 0x01, 0x7F, 0xFE]),
            _ => rng.next_u64() as u8,
        })
        .collect();
    if !v.is_empty() && rng.chance(1, 3) {
        // Exactly one 0xFF somewhere, with data after it.
        for b in v.iter_mut() {
            if *b == 0xFF {
                *b = 0xFE;
            }
        }
        let p = rng.below(v.len() as u64) as usize;
        v[p] = 0xFF;
    }
    (v,)
}
