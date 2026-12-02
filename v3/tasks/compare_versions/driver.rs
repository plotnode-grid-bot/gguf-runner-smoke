pub type Input = (String, String);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::compare_versions(&i.0, &i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::compare_versions(&i.0, &i.1))
}

pub fn show(i: &Input) -> String {
    format!("compare_versions({:?}, {:?})", i.0, i.1)
}

fn c(a: &str, b: &str) -> Input {
    (a.to_string(), b.to_string())
}

pub fn public_examples() -> Vec<Input> {
    vec![c("1.10", "1.9"), c("2.0-rc", "2"), c("1.02", "1.2")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        c("0", "0"),
        c("1", "1.0"),
        c("1.0.0.0", "1"),
        c("1.0.0.1", "1"),
        c("1.2.3.4.5", "1"),
        c("1.2.3.4", "1.2.3.4"),
        c("2", "10"),
        c("1.10.0", "1.9.9"),
        c("65535", "65534"),
        c("65536", "1"),
        c("99999", "1"),
        c("100000", "1"),
        c("4294967296", "1"),
        c("01", "1"),
        c("1.00", "1.0"),
        c("+1", "1"),
        c("1.+2", "1.2"),
        c("-1", "1"),
        c("", "1"),
        c("1.", "1"),
        c(".1", "1"),
        c("1..2", "1.2"),
        c("v1", "1"),
        c(" 1", "1"),
        c("1-", "1"),
        c("1-RC", "1"),
        c("1-rc1", "1"),
        c("1-a-b", "1"),
        c("1-rc", "1-rc"),
        c("1-alpha", "1-beta"),
        c("1-rc", "1-beta"),
        c("1-a", "1-aa"),
        c("1.0-z", "1"),
        c("1.0.1-a", "1"),
        c("1", "1-zzz"),
        c("3.1-b", "3.1.0.0-a"),
    ]
}

const TAGS: &[&str] = &["alpha", "beta", "rc", "a", "aa", "b", "z", "rcb"];

fn version(rng: &mut Rng) -> (Vec<u32>, Option<String>) {
    let n = rng.between(1, 4) as usize;
    let mut parts = Vec::new();
    for _ in 0..n {
        parts.push(match rng.below(10) {
            0 => 65535,
            1 => rng.between(65530, 65535) as u32,
            2 => rng.between(10, 20) as u32,
            _ => rng.below(4) as u32,
        });
    }
    let tag = if rng.chance(1, 3) { Some(rng.pick(TAGS).to_string()) } else { None };
    (parts, tag)
}

fn near(rng: &mut Rng, v: &(Vec<u32>, Option<String>)) -> (Vec<u32>, Option<String>) {
    let (mut parts, mut tag) = v.clone();
    match rng.below(6) {
        0 => {}
        1 => {
            let k = rng.below(parts.len() as u64) as usize;
            parts[k] = if rng.chance(1, 2) { parts[k].saturating_add(1).min(65535) } else { parts[k].saturating_sub(1) };
        }
        2 if parts.len() < 4 => parts.push(if rng.chance(3, 4) { 0 } else { 1 }),
        3 if parts.len() > 1 && *parts.last().unwrap() == 0 => {
            parts.pop();
        }
        4 => tag = if tag.is_some() && rng.chance(1, 2) { None } else { Some(rng.pick(TAGS).to_string()) },
        _ => return version(rng),
    }
    (parts, tag)
}

fn render(v: &(Vec<u32>, Option<String>)) -> String {
    let mut s = v.0.iter().map(|p| p.to_string()).collect::<Vec<_>>().join(".");
    if let Some(t) = &v.1 {
        s.push('-');
        s.push_str(t);
    }
    s
}

fn spoil(rng: &mut Rng, s: &str) -> String {
    let mut s = s.to_string();
    match rng.below(12) {
        0 => s.insert(0, '0'),
        1 => s.insert(0, '+'),
        2 => s.push('.'),
        3 => s.insert(0, 'v'),
        4 => s = s.replacen('.', "..", 1),
        5 => s.push_str(".1.2.3.4"),
        6 => s = format!("{}-RC", s.split('-').next().unwrap()),
        7 => s = format!("{}-", s.split('-').next().unwrap()),
        8 => s = format!("{}-rc1", s.split('-').next().unwrap()),
        9 => s = s.replacen('.', ".0", 1),
        10 => s = s.replacen('5', "6", 1),
        _ => s.push(' '),
    }
    s
}

pub fn random_case(rng: &mut Rng) -> Input {
    let a = version(rng);
    let b = near(rng, &a);
    let (mut sa, mut sb) = (render(&a), render(&b));
    if rng.chance(1, 4) {
        if rng.chance(1, 2) {
            sa = spoil(rng, &sa);
        } else {
            sb = spoil(rng, &sb);
        }
    }
    (sa, sb)
}
