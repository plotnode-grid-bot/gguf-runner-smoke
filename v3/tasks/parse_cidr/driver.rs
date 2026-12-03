pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::parse_cidr(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::parse_cidr(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("parse_cidr({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("192.168.4.0/22"), s("10.0.0.1/24")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""), s("/"), s("0.0.0.0/0"), s("0.0.0.0/32"), s("255.255.255.255/32"), s("255.255.255.255/31"),
        s("255.255.255.254/31"), s("128.0.0.0/1"), s("128.0.0.0/0"), s("0.0.0.1/0"), s("0.0.0.1/32"),
        s("1.0.0.0/0"), s("10.0.0.0/8"), s("10.0.0.0/7"), s("10.0.0.0/33"), s("10.0.0.0/32"),
        s("10.0.0.0/08"), s("10.0.0.0/+8"), s("10.0.0.0/ 8"), s("10.0.0.0/8 "), s(" 10.0.0.0/8"),
        s("10.0.0.0/8\n"), s("010.0.0.0/8"), s("10.00.0.0/8"), s("10.0.0.0/"), s("10.0.0.0"),
        s("10.0.0/8"), s("10.0.0.0.0/8"), s("10.0.0.256/32"), s("10.0.0.255/32"), s("10.0.0.999/32"),
        s("10.0.0.1000/32"), s("+10.0.0.0/8"), s("10..0.0/8"), s(".10.0.0/8"), s("10.0.0./8"),
        s("10.0.0.0//8"), s("10.0.0.0/8/8"), s("a.b.c.d/8"), s("10.0.0.0/\u{663}"), s("192.168.0.0/16"),
        s("192.168.1.0/16"), s("172.16.0.0/12"), s("172.17.0.0/12"), s("0.0.0.0/00"), s("1.2.3.4/32"),
        s("10.0.0.0\t/8"), s("-1.0.0.0/8"),
    ]
}

fn octet(rng: &mut Rng) -> u32 {
    *rng.pick(&[0u32, 0, 1, 127, 128, 192, 254, 255, 255, 10, 64])
}

pub fn random_case(rng: &mut Rng) -> Input {
    let len = *rng.pick(&[0u32, 1, 7, 8, 9, 15, 16, 24, 25, 30, 31, 32, 32, 12, 22]);
    let mut ip: u32 = 0;
    for _ in 0..4 {
        ip = (ip << 8) | if rng.chance(1, 3) { rng.below(256) as u32 } else { octet(rng) };
    }
    let mask = if len == 0 { 0 } else { u32::MAX << (32 - len) };
    if rng.chance(5, 6) {
        ip &= mask;
    }
    let mut parts: Vec<String> = (0..4).map(|k| ((ip >> (24 - 8 * k)) & 255).to_string()).collect();
    let mut plen = len.to_string();
    let mut sep = "/".to_string();
    match rng.below(40) {
        0 => { let k = rng.below(4) as usize; parts[k] = format!("0{}", parts[k]); }
        1 => { let k = rng.below(4) as usize; parts[k] = format!("+{}", parts[k]); }
        2 => { let k = rng.below(4) as usize; parts[k] = rng.pick(&["256", "300", "999", "1000"]).to_string(); }
        3 => plen = rng.pick(&["33", "40", "99", "100", "032", "00", "08"]).to_string(),
        4 => plen = format!("+{plen}"),
        5 => plen = String::new(),
        6 => { let k = rng.below(4) as usize; parts[k] = String::new(); }
        7 => { parts.pop(); }
        8 => { let x = parts[0].clone(); parts.push(x); }
        9 => sep = "".to_string(),
        10 => sep = "//".to_string(),
        11 => plen = format!("{plen} "),
        12 => plen = format!("{plen}\n"),
        13 => parts[0] = format!(" {}", parts[0]),
        14 => { let k = rng.below(4) as usize; parts[k] = format!("{} ", parts[k]); }
        15 => { let k = rng.below(4) as usize; parts[k] = "x".to_string(); }
        16 => parts[3] = format!("{}\t", parts[3]),
        17 => plen = format!("{plen}/{plen}"),
        _ => {}
    }
    (format!("{}{}{}", parts.join("."), sep, plen),)
}
