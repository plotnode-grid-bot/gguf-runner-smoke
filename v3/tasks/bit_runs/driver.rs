pub type Input = (u32, u32);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::bit_runs(i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::bit_runs(i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("bit_runs({:#034b}, {})", i.0, i.1)
}

pub fn public_examples() -> Vec<Input> {
    vec![(0b1101_1100, 1), (0b1101_1100, 3)]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        (0, 0),
        (0, 1),
        (1, 0),
        (1, 1),
        (1, 2),
        (2, 1),
        (3, 2),
        (3, 3),
        (0b101, 1),
        (0b101, 2),
        (0b1011, 2),
        (0b1011, 1),
        (0b110011, 2),
        (0b110111, 3),
        (0x8000_0000, 0),
        (0x8000_0000, 1),
        (0x8000_0000, 2),
        (0x8000_0001, 0),
        (0x8000_0001, 1),
        (0x8000_0001, 2),
        (0xc000_0003, 2),
        (0xc000_0003, 3),
        (0xffff_ffff, 0),
        (0xffff_ffff, 1),
        (0xffff_ffff, 31),
        (0xffff_ffff, 32),
        (0xffff_ffff, 33),
        (0xffff_ffff, u32::MAX),
        (0x7fff_ffff, 31),
        (0x7fff_ffff, 32),
        (0xffff_fffe, 31),
        (0xffff_fffe, 32),
        (0x7fff_fffe, 30),
        (0xaaaa_aaaa, 1),
        (0xaaaa_aaaa, 2),
        (0x5555_5555, 1),
        (0x5555_5555, 2),
        (0xf0f0_f0f0, 4),
        (0xf0f0_f0f0, 5),
        (0x0f0f_0f0f, 4),
        (0x0ff0_0ff0, 4),
        (0xff00_00ff, 8),
        (0xff00_00ff, 9),
        (0x0000_ffff, 16),
        (0xffff_0000, 16),
        (0xffff_0000, 17),
        (0x1234_5678, 2),
        (0xdead_beef, 3),
        (0xdead_beef, 0),
        (0xdead_beef, 100),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let x: u32 = match rng.below(8) {
        0 => *rng.pick(&[0u32, 1, 0x8000_0000, 0x8000_0001, u32::MAX, 0x7fff_ffff, 0xffff_fffe, 0xc000_0003]),
        1 => rng.next_u64() as u32,
        2 => (rng.next_u64() as u32) & (rng.next_u64() as u32),
        3 => (rng.next_u64() as u32) | (rng.next_u64() as u32),
        _ => {
            // Alternate clear and set stretches of random length, from the low end.
            let mut x = 0u32;
            let mut bit = rng.below(3) as u32;
            let mut set = rng.chance(1, 2);
            while bit < 32 {
                let len = rng.between(1, 8) as u32;
                if set {
                    for k in bit..(bit + len).min(32) {
                        x |= 1 << k;
                    }
                }
                bit += len;
                set = !set;
            }
            x
        }
    };
    let min_len = match rng.below(8) {
        0 => 0,
        1 | 2 => 1,
        3 | 4 => rng.between(2, 4) as u32,
        5 => rng.between(5, 12) as u32,
        6 => *rng.pick(&[16u32, 31, 32, 33]),
        _ => rng.next_u64() as u32,
    };
    (x, min_len)
}
