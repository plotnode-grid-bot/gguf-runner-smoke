pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::parse_duration(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::parse_duration(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("parse_duration({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("1h30m5s"), s("90m"), s("1m1h")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""),
        s("0s"),
        s("0h0m0s"),
        s("00s"),
        s("05s"),
        s("0m05s"),
        s("10m"),
        s("1h"),
        s("1m"),
        s("1s"),
        s("1h5s"),
        s("5s1h"),
        s("1s1m"),
        s("1m1m"),
        s("1s1s"),
        s("1h1h"),
        s("1h1m1s1s"),
        s("5"),
        s("1h5"),
        s("h"),
        s("1hm"),
        s("1h m"),
        s(" 1h"),
        s("1h "),
        s("+1s"),
        s("-1s"),
        s("1H"),
        s("1M"),
        s("1S"),
        s("1d"),
        s("1.5h"),
        s("1é"),
        s("999999m59s"),
        s("18446744073709551615s"),
        s("18446744073709551616s"),
        s("99999999999999999999999s"),
        s("5124095576030431h"),
        s("5124095576030430h"),
        s("5124095576030430h15m"),
        s("5124095576030430h2815s"),
        s("5124095576030430h2816s"),
        s("307445734561825860m"),
        s("307445734561825861m"),
        s("307445734561825860m15s"),
        s("307445734561825860m16s"),
        s("18446744073709551615m"),
        s("18446744073709551614s1h"),
        s("1h18446744073709551615s"),
        s("0h18446744073709551615s"),
    ]
}

const BIG: &[u64] = &[
    0, 1, 59, 60, 61, 3599, 3600, 90, 100, 5124095576030430, 5124095576030431, 307445734561825860,
    307445734561825861, 18446744073709551615,
];

fn number(rng: &mut Rng) -> String {
    match rng.below(8) {
        0 | 1 => rng.below(10).to_string(),
        2 | 3 | 4 => rng.below(200).to_string(),
        5 => ["59", "60", "61", "3599", "3600", "90", "100"][rng.below(7) as usize].to_string(),
        6 => rng.below(1_000_000).to_string(),
        _ => (rng.next_u64() >> (rng.below(30) + 34)).to_string(),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let units = ['h', 'm', 's'];
    let mut parts: Vec<(String, char)> = Vec::new();
    for &u in &units {
        if rng.chance(2, 3) {
            parts.push((number(rng), u));
        }
    }
    if parts.is_empty() && rng.chance(7, 8) {
        parts.push((number(rng), *rng.pick(&units)));
    }
    // Overflow pressure: put a huge number on h or m and a big seconds part after it.
    if rng.chance(1, 4) && !parts.is_empty() {
        let k = rng.below(parts.len() as u64) as usize;
        let per = match parts[k].1 { 'h' => 3600u64, 'm' => 60, _ => 1 };
        let top = u64::MAX / per;
        parts[k].0 = (top - rng.below(3).min(top)).to_string();
    }
    if rng.chance(2, 5) && !parts.is_empty() {
        // Exactly one defect, so the outcome turns on one rule.
        let k = rng.below(parts.len() as u64) as usize;
        match rng.below(10) {
            0 => parts[k].0 = format!("0{}", parts[k].0),
            1 => parts[k].0 = format!("+{}", parts[k].0),
            2 => parts[k].1 = parts[k].1.to_ascii_uppercase(),
            3 => parts[k].1 = *rng.pick(&['d', 'x', 'w', ' ']),
            4 => parts[k].0 = String::new(),
            5 => {
                let d = parts[k].clone();
                parts.insert(k, d);
            }
            6 if parts.len() > 1 => {
                let j = rng.below(parts.len() as u64) as usize;
                parts.swap(k, j);
            }
            7 => parts[k].0.push_str(&"9".repeat(rng.between(1, 25) as usize)),
            8 => parts[k].0 = format!("{} ", parts[k].0),
            _ => parts[k].0 = "00".to_string(),
        }
    }
    let mut text: String = parts.iter().map(|(n, u)| format!("{n}{u}")).collect();
    match rng.below(14) {
        0 => text.push_str(&rng.below(100).to_string()),
        1 => text.insert(0, ' '),
        2 => text.push('.'),
        3 => text.push('\n'),
        _ => {}
    }
    (text,)
}
