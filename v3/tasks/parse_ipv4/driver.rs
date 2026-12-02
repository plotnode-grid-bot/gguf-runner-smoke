pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::parse_ipv4(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::parse_ipv4(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("parse_ipv4({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("192.168.0.1"), s("1.2.3"), s("1.2.3.04"), s("255.255.255.255")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""),
        s("..."),
        s("0.0.0.0"),
        s("0.0.0.1"),
        s("1.0.0.0"),
        s("127.0.0.1"),
        s("255.255.255.254"),
        s("255.255.255.256"),
        s("256.0.0.0"),
        s("0.256.0.0"),
        s("0.0.256.0"),
        s("0.0.0.256"),
        s("0.0.0.255"),
        s("0.0.0.300"),
        s("0.0.0.1000"),
        s("0.0.0.0001"),
        s("0.0.0.00"),
        s("0.0.0.000"),
        s("00.0.0.0"),
        s("0.00.0.0"),
        s("01.2.3.4"),
        s("1.2.3.4."),
        s(".1.2.3.4"),
        s("1.2.3.4.5"),
        s("1.2"),
        s("1"),
        s("1..2.3"),
        s("1.2..3"),
        s("1.2.3."),
        s("1.2.3.+4"),
        s("+1.2.3.4"),
        s("1.2.3.-4"),
        s("-1.2.3.4"),
        s(" 1.2.3.4"),
        s("1.2.3.4 "),
        s("1. 2.3.4"),
        s("1.2.3.4\n"),
        s("1.2.3.4a"),
        s("a.b.c.d"),
        s("1,2,3,4"),
        s("1.2.3.0x4"),
        s("1.2.3.\u{0664}"),
        s("1.2.3.４"),
        s("99999999999999999999.1.1.1"),
        s("1.1.1.4294967296"),
        s("1.1.1.18446744073709551616"),
        s(&format!("1.1.1.{}", "9".repeat(100))),
        s(&format!("1.1.1.{}", "0".repeat(100))),
        s("10.20.30.40"),
        s("8.8.8.8"),
        s("128.0.0.0"),
        s("200.100.50.25"),
    ]
}

const PARTS: &[&str] = &["0", "1", "9", "10", "99", "100", "199", "200", "249", "250", "255", "127", "128", "64"];

pub fn random_case(rng: &mut Rng) -> Input {
    let mut parts: Vec<String> = (0..4).map(|_| rng.pick(PARTS).to_string()).collect();
    if rng.chance(1, 4) {
        let k = rng.below(4) as usize;
        parts[k] = rng.below(256).to_string();
    }
    if rng.chance(1, 2) {
        // One defect, so the outcome turns on one rule.
        let k = rng.below(4) as usize;
        match rng.below(14) {
            0 => parts[k] = format!("0{}", parts[k]),
            1 => parts[k] = if rng.chance(1, 3) { "256".to_string() } else { rng.between(256, 999).to_string() },
            2 => parts[k] = format!("+{}", parts[k]),
            3 => parts[k] = String::new(),
            4 => parts.push(rng.pick(PARTS).to_string()),
            5 => {
                parts.pop();
            }
            6 => parts[k] = format!("{} ", parts[k]),
            7 => parts[k] = format!("{}{}", parts[k], rng.pick(&["a", "x", "-", "\u{0663}", "_"])),
            8 => parts[k] = "9".repeat(rng.between(4, 30) as usize),
            9 => parts[k] = "0".repeat(rng.between(2, 5) as usize),
            10 => parts[k] = rng.between(1000, 9999).to_string(),
            11 => parts[k] = format!("-{}", parts[k]),
            12 => parts[k] = format!("00{}", parts[k]),
            _ => {
                let t = parts[k].clone();
                parts[k] = format!("{t}.");
            }
        }
    }
    let mut text = parts.join(".");
    if rng.chance(1, 14) {
        text.push(*rng.pick(&[' ', '\n', '.']));
    }
    (text,)
}
