pub type Input = (Vec<u8>,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::decode_varint(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::decode_varint(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("decode_varint({:?})", i.0)
}

fn b(v: &[u8]) -> Input {
    (v.to_vec(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![b(&[0x01, 0x80, 0x01]), b(&[0x05, 0x80, 0x00])]
}

fn enc(mut v: u64) -> Vec<u8> {
    let mut out = Vec::new();
    loop {
        let low = (v & 0x7f) as u8;
        v >>= 7;
        if v == 0 {
            out.push(low);
            return out;
        }
        out.push(low | 0x80);
    }
}

pub fn edge_cases() -> Vec<Input> {
    let mut max = enc(u64::MAX);
    let mut v = vec![
        b(&[]),
        b(&[0x00]),
        b(&[0x00, 0x00, 0x00]),
        b(&[0x7f]),
        b(&[0x80]),
        b(&[0x80, 0x80]),
        b(&[0x80, 0x01]),
        b(&[0x80, 0x00]),
        b(&[0xff, 0x00]),
        b(&[0x81, 0x80, 0x00]),
        b(&[0x81, 0x80, 0x80, 0x00]),
        b(&[0x01, 0x80, 0x80, 0x01, 0x00]),
        b(&[0xff, 0x7f]),
        b(&[0xff, 0xff, 0x03]),
        b(&[0x80, 0x80, 0x01, 0x05]),
        b(&[0x05, 0x80]),
        b(&[0x05, 0x06, 0x87]),
    ];
    v.push((max.clone(),));
    // u64::MAX followed by a value.
    max.push(0x2a);
    v.push((max,));
    // Tenth byte 0x00, 0x01, 0x02, 0x7f, 0x80.
    for last in [0x00u8, 0x01, 0x02, 0x03, 0x7f, 0x80, 0xff] {
        let mut x = vec![0xffu8; 9];
        x.push(last);
        v.push((x,));
    }
    for last in [0x00u8, 0x01, 0x02] {
        let mut x = vec![0x80u8; 9];
        x.push(last);
        v.push((x,));
    }
    // 2^63 exactly, then 2^63 with an eleventh byte, then eleven bytes.
    v.push((enc(1u64 << 63),));
    let mut e = vec![0x80u8; 9];
    e.extend_from_slice(&[0x81, 0x00]);
    v.push((e,));
    let mut e = vec![0x80u8; 10];
    e.push(0x00);
    v.push((e,));
    let mut e = vec![0xffu8; 10];
    e.push(0x01);
    v.push((e,));
    v.push((vec![0x80; 12],));
    v
}

fn value(rng: &mut Rng) -> u64 {
    match rng.below(9) {
        0 => 0,
        1 => 127,
        2 => 128,
        3 => 16383 + rng.below(3),
        4 => 1u64 << rng.below(64),
        5 => u64::MAX - rng.below(3),
        6 => rng.below(300),
        _ => rng.next_u64() >> rng.below(64),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = rng.below(5) as usize;
    let mut items: Vec<Vec<u8>> = (0..n).map(|_| enc(value(rng))).collect();
    if n > 0 && rng.chance(2, 5) {
        let k = rng.below(n as u64) as usize;
        let item = &mut items[k];
        match rng.below(7) {
            // Overlong: pad with continuation bytes and a zero end.
            0 | 1 => {
                let pad = rng.below(3) as usize + 1;
                let last = item.len() - 1;
                item[last] |= 0x80;
                for _ in 1..pad {
                    item.push(0x80);
                }
                item.push(0x00);
            }
            // Tenth byte too large.
            2 => {
                let mut x = vec![0x80 | (rng.below(128) as u8); 9];
                x[0] |= 0x80;
                x.push(*rng.pick(&[2u8, 3, 0x10, 0x7f]));
                *item = x;
            }
            // Ten bytes then more.
            3 => {
                let mut x = vec![0x80u8 | rng.below(128) as u8; 9];
                x.push(0x80 | rng.below(2) as u8);
                x.push(rng.below(2) as u8);
                *item = x;
            }
            // Truncate the last item (only meaningful when it is last).
            4 => {
                let last = item.len() - 1;
                item[last] |= 0x80;
            }
            // Maximum length with a one in the tenth byte.
            5 => {
                let mut x = vec![0xffu8; 9];
                x.push(1);
                *item = x;
            }
            _ => {
                let last = item.len() - 1;
                item[last] = 0x80;
            }
        }
    }
    let mut out: Vec<u8> = items.concat();
    if rng.chance(1, 8) && !out.is_empty() {
        // Cut the final byte, which usually leaves a dangling integer.
        out.pop();
    }
    (out,)
}
