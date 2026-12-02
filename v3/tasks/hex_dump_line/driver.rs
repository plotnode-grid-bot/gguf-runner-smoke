pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::hex_dump_line(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::hex_dump_line(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("hex_dump_line({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("0010: 48 65 6c 6c 6f"), s("0010: 48  65"), s("0010:"), s("00FF: aB")]
}

fn bytes16(n: usize) -> String {
    (0..n).map(|k| format!(" {:02x}", k * 7 % 256)).collect()
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""),
        s(":"),
        s("0000:"),
        s("0000: "),
        s("0000: 00"),
        s("0000:00"),
        s("0000 : 00"),
        s("0000; 00"),
        s("0000 00"),
        s("000: 00"),
        s("00000: 00"),
        s("0: 00"),
        s(": 00"),
        s("0000: 0"),
        s("0000: 000"),
        s("0000: 0 0"),
        s("0000: 00 0"),
        s("0000: 00 000"),
        s("0000: 00 "),
        s("0000: 00  "),
        s("0000:  00"),
        s("0000: 00  00"),
        s("0000: 00\t00"),
        s("0000:\t00"),
        s(" 0000: 00"),
        s("0000: 00\n"),
        s("0000: 00\r"),
        s("x0000: 00"),
        s("0000: 0g"),
        s("0000: g0"),
        s("0000: zz"),
        s("000g: 00"),
        s("g000: 00"),
        s("0000: +1"),
        s("0000: 1+"),
        s("0000: -1"),
        s("+000: 00"),
        s("-000: 00"),
        s("0x00: 00"),
        s("0000: 0x"),
        s("0000: aF Ff fF Ab"),
        s("ABCD: ef"),
        s("abcd: EF"),
        s("AbCd: eF"),
        s("ffff: 00"),
        s("FFFF: FF"),
        s("ffff: 00 00"),
        s("fffe: 00 00"),
        s("fffe: 00 00 00"),
        s("fff0: 00 01 02 03 04 05 06 07 08 09 0a 0b 0c 0d 0e 0f"),
        s("fff1: 00 01 02 03 04 05 06 07 08 09 0a 0b 0c 0d 0e 0f"),
        s("fff8: 00 01 02 03 04 05 06 07"),
        s("fff9: 00 01 02 03 04 05 06 07"),
        s("fff7: 00 01 02 03 04 05 06 07 08"),
        s("fff8: 00 01 02 03 04 05 06 07 08"),
        s("0003: 00 01 02"),
        s("00ff: 00 01 02"),
        s("0100: 00"),
        s("1000: 00"),
        s("0000: 00 01 02 03 04 05 06 07 08 09 0a 0b 0c 0d 0e 0f"),
        s("0000: 00 01 02 03 04 05 06 07 08 09 0a 0b 0c 0d 0e 0f 10"),
        s("0000: 00 01 02 03 04 05 06 07 08 09 0a 0b 0c 0d 0e 0f 10 11 12"),
        s("0000: 00 01 02 03 04 05 06 07 08 09 0a 0b 0c 0d 0e"),
        s("0000: é"),
        s("0000: 0é"),
        s("0000: éé"),
        s("0000: €"),
        s("é000: 00"),
        s("0000: 00 é0"),
        s("００００: 00"),
    ]
}

fn hex2(rng: &mut Rng, v: u64) -> String {
    match rng.below(3) {
        0 => format!("{:02x}", v),
        1 => format!("{:02X}", v),
        _ => {
            let t = format!("{:02x}", v);
            let mut o = String::new();
            for ch in t.chars() {
                if rng.chance(1, 2) {
                    o.push(ch.to_ascii_uppercase());
                } else {
                    o.push(ch);
                }
            }
            o
        }
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let count = match rng.below(5) {
        0 => 1,
        1 => 16,
        _ => rng.between(1, 16),
    };
    let offset = match rng.below(5) {
        0 => rng.below(0x10000),
        1 => (0x10000 - count).saturating_sub(rng.below(3)),
        2 => 0x10000 - count + rng.below(3).min(count),
        3 => rng.below(0x40),
        _ => 0xffff - rng.below(20),
    };
    let offset = offset.min(0xffff);
    let mut off_text = {
        let a = hex2(rng, offset >> 8);
        a + &hex2(rng, offset & 0xff)
    };
    let mut items: Vec<String> = (0..count)
        .map(|_| {
            let v = rng.below(256);
            hex2(rng, v)
        })
        .collect();
    let mut sep = vec![" ".to_string(); count as usize];
    let mut colon = ":".to_string();
    let mut tail = String::new();
    if rng.chance(1, 2) {
        let k = rng.below(count) as usize;
        match rng.below(14) {
            0 => sep[k] = "  ".to_string(),
            1 => sep[k] = "\t".to_string(),
            2 => items[k] = items[k][..1].to_string(),
            3 => items[k].push('0'),
            4 => items[k] = format!("+{}", &items[k][1..]),
            5 => items[k] = format!("{}g", &items[k][..1]),
            6 => off_text.pop().map(|_| ()).unwrap_or(()),
            7 => off_text.push('0'),
            8 => colon = rng.pick(&[";", " :", "", ".", ": "]).to_string(),
            9 => tail = rng.pick(&[" ", "\n", "  ", "\r"]).to_string(),
            10 => off_text = format!("+{}", &off_text[1..]),
            11 => items[k] = "é".to_string(),
            12 => items.truncate(0),
            _ => {
                let more = rng.between(1, 3);
                for _ in 0..more {
                    items.push(hex2(rng, 0));
                    sep.push(" ".to_string());
                }
            }
        }
    }
    let mut text = format!("{off_text}{colon}");
    for (k, it) in items.iter().enumerate() {
        text.push_str(&sep[k.min(sep.len() - 1)]);
        text.push_str(it);
    }
    text.push_str(&tail);
    if rng.chance(1, 40) {
        text.insert(0, ' ');
    }
    (text,)
}
