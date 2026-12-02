pub type Input = (u32, u32, u32);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::pack_rgb565(i.0, i.1, i.2))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::pack_rgb565(i.0, i.1, i.2))
}

pub fn show(i: &Input) -> String {
    format!("pack_rgb565({}, {}, {})", i.0, i.1, i.2)
}

pub fn public_examples() -> Vec<Input> {
    vec![(255, 128, 0), (8, 4, 8), (256, 0, 0)]
}

pub fn edge_cases() -> Vec<Input> {
    let mut v = vec![
        (0, 0, 0),
        (255, 255, 255),
        (0, 256, 0),
        (0, 0, 256),
        (255, 255, 256),
        (u32::MAX, 0, 0),
        (0, u32::MAX, 0),
        (0, 0, u32::MAX),
        (u32::MAX, u32::MAX, u32::MAX),
        (7, 3, 7),
        (255, 0, 0),
        (0, 255, 0),
        (0, 0, 255),
        (254, 254, 254),
        (248, 252, 248),
        (247, 251, 247),
        (1, 2, 4),
        (100, 150, 200),
        (128, 128, 128),
        (4, 2, 4),
        (12, 6, 12),
    ];
    // Every 5-bit and 6-bit level once, so each expand formula is checked at every step.
    for k in 0..64u32 {
        v.push(((k % 32) * 8, k * 4, 255 - (k % 32) * 8));
    }
    v
}

pub fn random_case(rng: &mut Rng) -> Input {
    let ch = |rng: &mut Rng| -> u32 {
        match rng.below(8) {
            0 => 0,
            1 => 255,
            2 => 256 + rng.below(3) as u32,
            3 => rng.next_u64() as u32,
            4 => rng.between(0, 15) as u32,
            5 => 248 + rng.below(8) as u32,
            _ => rng.below(256) as u32,
        }
    };
    let bad_ok = rng.chance(1, 6);
    let (mut r, mut g, mut b) = (ch(rng), ch(rng), ch(rng));
    if !bad_ok {
        r %= 256;
        g %= 256;
        b %= 256;
    }
    (r, g, b)
}
