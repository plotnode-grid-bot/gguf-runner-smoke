pub type Input = (bool, u32, u32, u32);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::rgb565(i.0, i.1, i.2, i.3))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::rgb565(i.0, i.1, i.2, i.3))
}

pub fn show(i: &Input) -> String {
    format!("rgb565(unpack={}, {}, {}, {})", i.0, i.1, i.2, i.3)
}

pub fn public_examples() -> Vec<Input> {
    vec![(false, 255, 128, 0), (true, 64512, 0, 0), (true, 2081, 0, 0)]
}

pub fn edge_cases() -> Vec<Input> {
    let mut v = vec![
        (false, 0, 0, 0),
        (false, 255, 255, 255),
        (false, 256, 0, 0),
        (false, 0, 256, 0),
        (false, 0, 0, 256),
        (false, 255, 255, 256),
        (false, u32::MAX, 0, 0),
        (false, 0, u32::MAX, 0),
        (false, 0, 0, u32::MAX),
        (false, 7, 3, 7),
        (false, 8, 4, 8),
        (false, 255, 0, 0),
        (false, 0, 255, 0),
        (false, 0, 0, 255),
        (false, 254, 254, 254),
        (false, 248, 252, 248),
        (false, 247, 251, 247),
        (false, 1, 2, 4),
        (false, 100, 150, 200),
        (true, 0, 0, 0),
        (true, 0, 5, 7),
        (true, 65535, 0, 0),
        (true, 65535, 1, 1),
        (true, 65535, u32::MAX, u32::MAX),
        (true, 65536, 0, 0),
        (true, 65537, 0, 0),
        (true, u32::MAX, 0, 0),
        (true, 1 << 16, 0, 0),
        (true, 1, 0, 0),
        (true, 31, 0, 0),
        (true, 32, 0, 0),
        (true, 63 * 32, 0, 0),
        (true, 2048, 0, 0),
        (true, 2048 * 31, 0, 0),
        (true, 0xF800, 9, 9),
        (true, 0x07E0, 9, 9),
        (true, 0x001F, 9, 9),
        (true, 0x8410, 0, 0),
        (true, 0xFFDF, 0, 0),
    ];
    for r5 in [0u32, 1, 2, 15, 16, 30, 31] {
        v.push((true, r5 * 2048 + 33, 7, 1));
    }
    v
}

pub fn random_case(rng: &mut Rng) -> Input {
    if rng.chance(1, 2) {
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
        (false, r, g, b)
    } else {
        let x = match rng.below(8) {
            0 => 0,
            1 => 65535,
            2 => 65536 + rng.below(3) as u32,
            3 => rng.next_u64() as u32,
            4 => rng.below(64) as u32,
            _ => rng.below(65536) as u32,
        };
        let (y, z) = if rng.chance(1, 2) { (0, 0) } else { (rng.next_u64() as u32, rng.below(300) as u32) };
        (true, x, y, z)
    }
}
