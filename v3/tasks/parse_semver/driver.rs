pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::parse_semver(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::parse_semver(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("parse_semver({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("1.2.3"), s("1.0.0-rc.1"), s("1.0.0-01")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""), s("1"), s("1.2"), s("1.2.3.4"), s("0.0.0"), s("01.2.3"), s("1.02.3"), s("1.2.03"), s("+1.2.3"),
        s("1.+2.3"), s("v1.2.3"), s(" 1.2.3"), s("1.2.3 "), s("1.2.3\n"), s("1..3"), s(".1.2"), s("1.2.3."),
        s("18446744073709551615.0.0"), s("18446744073709551616.0.0"), s("0.0.18446744073709551615"),
        s("0.0.18446744073709551616"), s("99999999999999999999999.0.0"), s("1.2.3-"), s("1.2.3-a"), s("1.2.3-0"),
        s("1.2.3-00"), s("1.2.3-01"), s("1.2.3-0a"), s("1.2.3-00x"), s("1.2.3-a.b"), s("1.2.3-a..b"), s("1.2.3-a."),
        s("1.2.3-.a"), s("1.2.3-a-b"), s("1.2.3--"), s("1.2.3---a"), s("1.2.3-a_b"), s("1.2.3-A.Z"), s("1.2.3-1.2.3"),
        s("1.2.3-18446744073709551615"), s("1.2.3-18446744073709551616"), s("1.2.3-x.18446744073709551616"),
        s("1.2.3+build"), s("1.2.3-a+b"), s("1.2.3-a+"), s("1-2.3"), s("1.2-3.4"), s("1.2.3-é"), s("1.2.3-1a.0"),
        s("1.2.3-+1"), s("1.2.3-0.0.0"), s("1.2.3-a b"), s("1.0.0-alpha.1"),
    ]
}

const NUMS: &[&str] = &["0", "1", "2", "10", "255", "18446744073709551615", "18446744073709551616", "01", "007", "+1", "", "99999999999999999999999"];
const IDS: &[&str] = &["alpha", "beta", "rc", "0", "1", "10", "01", "0a", "00x", "a-b", "-", "--x", "x9", "9x", "Z", "18446744073709551615", "18446744073709551616", "", "a_b", "é", "a+b"];

pub fn random_case(rng: &mut Rng) -> Input {
    let mut parts: Vec<String> = Vec::new();
    for _ in 0..3 {
        if rng.chance(1, 8) {
            parts.push(rng.pick(NUMS).to_string());
        } else {
            let m = *rng.pick(&[3u64, 12, 300]);
            parts.push(rng.below(m).to_string());
        }
    }
    match rng.below(24) {
        0 => { parts.pop(); }
        1 => parts.push("4".to_string()),
        _ => {}
    }
    let mut out = parts.join(".");
    if rng.chance(2, 3) {
        out.push('-');
        let n = rng.between(1, 3);
        let ids: Vec<String> = (0..n)
            .map(|_| if rng.chance(1, 2) { rng.below(6).to_string() } else { rng.pick(IDS).to_string() })
            .collect();
        out.push_str(&ids.join("."));
    }
    match rng.below(28) {
        0 => out.push_str("+b1"),
        1 => out.insert(0, 'v'),
        2 => out.push(' '),
        3 => out.push('\n'),
        _ => {}
    }
    (out,)
}
