pub type Input = (Vec<String>,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    let v: Vec<&str> = i.0.iter().map(|s| s.as_str()).collect();
    format!("{:?}", candidate::sum_money(&v))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    let v: Vec<&str> = i.0.iter().map(|s| s.as_str()).collect();
    format!("{:?}", reference::sum_money(&v))
}

pub fn show(i: &Input) -> String {
    format!("sum_money(&{:?})", i.0)
}

fn c(items: &[&str]) -> Input {
    (items.iter().map(|s| s.to_string()).collect(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![c(&["12.34", "-0.50"]), c(&["1.00", "-1.25"])]
}

const MAX: &str = "92233720368547758.07";
const MIN: &str = "-92233720368547758.08";

pub fn edge_cases() -> Vec<Input> {
    vec![
        c(&[]),
        c(&["-0.00"]),
        c(&["-0.00", "-0.00"]),
        c(&["0.05"]),
        c(&["-0.05"]),
        c(&["-0.99"]),
        c(&["-1.00", "0.01"]),
        c(&["10.00", "-10.00"]),
        c(&["+1.00"]),
        c(&["01.00"]),
        c(&["00.00"]),
        c(&["1.5"]),
        c(&["1.500"]),
        c(&[".50"]),
        c(&["1."]),
        c(&["1,00"]),
        c(&[" 1.00"]),
        c(&["1.00 "]),
        c(&["-"]),
        c(&["--1.00"]),
        c(&["-.50"]),
        c(&["1e2"]),
        c(&["1.0a"]),
        c(&[""]),
        c(&[MAX]),
        c(&[MIN]),
        c(&["92233720368547758.08"]),
        c(&["-92233720368547758.09"]),
        c(&["100000000000000000.00"]),
        c(&["99999999999999999999999999999999999999999.00"]),
        c(&[MAX, "0.01"]),
        c(&[MAX, "0.01", "-0.01"]),
        c(&[MIN, "-0.01"]),
        c(&[MIN, "0.01"]),
        c(&["-92233720368547758.07", "-0.01"]),
        c(&[MAX, MIN]),
        c(&["46116860184273879.04", "46116860184273879.03"]),
        c(&["46116860184273879.04", "46116860184273879.04"]),
        c(&["0.10", "0.20"]),
        c(&["123456789.12", "-123456789.13"]),
        c(&["1.00", "x"]),
    ]
}

fn amount(rng: &mut Rng, big: bool) -> String {
    let neg = rng.chance(1, 2);
    let cents: u64 = if big {
        match rng.below(4) {
            0 => i64::MAX as u64 - rng.below(3),
            1 => i64::MAX as u64 / 2 + rng.below(3),
            2 => i64::MAX as u64 / 3,
            _ => (rng.next_u64() >> 1) >> rng.below(4),
        }
    } else {
        match rng.below(4) {
            0 => rng.below(100),
            1 => rng.below(10_000),
            2 => rng.below(1_000_000),
            _ => rng.next_u64() >> rng.between(10, 40),
        }
    };
    // For a negative amount, sometimes reach one cent further (i64::MIN).
    let cents = if neg && big && rng.chance(1, 3) && cents == i64::MAX as u64 { cents + 1 } else { cents };
    format!("{}{}.{:02}", if neg { "-" } else { "" }, cents / 100, cents % 100)
}

fn spoil(rng: &mut Rng, s: &str) -> String {
    match rng.below(10) {
        0 => format!("+{}", s.trim_start_matches('-')),
        1 => format!("0{}", s.trim_start_matches('-')),
        2 => s[..s.len() - 1].to_string(),
        3 => format!("{s}0"),
        4 => s.replace('.', ","),
        5 => format!(" {s}"),
        6 => s.split('.').next().unwrap().to_string(),
        7 => format!(".{}", s.split('.').nth(1).unwrap()),
        8 => "92233720368547758.08".to_string(),
        _ => "-92233720368547758.09".to_string(),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let big = rng.chance(1, 3);
    let n = rng.below(6);
    let mut items: Vec<String> = Vec::new();
    for _ in 0..n {
        let a = match rng.below(12) {
            0 => "-0.00".to_string(),
            1 => "0.00".to_string(),
            2 if big => MIN.to_string(),
            3 if big => MAX.to_string(),
            4 if big => (if rng.chance(1, 2) { "0.01" } else { "-0.01" }).to_string(),
            _ => amount(rng, big),
        };
        items.push(a);
    }
    if !items.is_empty() && rng.chance(1, 5) {
        let k = rng.below(items.len() as u64) as usize;
        items[k] = spoil(rng, &items[k]);
    }
    (items,)
}
