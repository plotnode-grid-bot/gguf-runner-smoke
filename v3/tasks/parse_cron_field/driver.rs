pub type Input = (String, u32, u32,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::parse_cron_field(&i.0, i.1, i.2))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::parse_cron_field(&i.0, i.1, i.2))
}

pub fn show(i: &Input) -> String {
    format!("parse_cron_field({:?}, {:?}, {:?})", i.0, i.1, i.2)
}

fn c(f: &str, lo: u32, hi: u32) -> Input {
    (f.to_string(), lo, hi)
}

pub fn public_examples() -> Vec<Input> {
    vec![c("*/20", 0, 59), c("5,1-3,2", 0, 59), c("*/10", 1, 31), c("0-5", 1, 31)]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        c("", 0, 59), c(",", 0, 59), c("1,", 0, 59), c(",1", 0, 59), c("1,,2", 0, 59), c("*", 0, 6), c("*", 1, 12), c("*", 5, 5),
        c("*/2", 0, 6), c("*/2", 1, 6), c("*/7", 0, 6), c("*/6", 0, 6), c("*/1", 3, 5), c("*/0", 0, 6), c("*/00", 0, 6),
        c("*/", 0, 6), c("/5", 0, 6), c("*/-1", 0, 6), c("*/+2", 0, 6), c("*/2/3", 0, 6), c("**", 0, 6), c("*-3", 0, 6),
        c("0", 0, 6), c("6", 0, 6), c("7", 0, 6), c("0", 1, 6), c("00", 0, 6), c("06", 0, 6), c("007", 1, 12), c("+3", 0, 6),
        c("-3", 0, 6), c("3-", 0, 6), c("3-3", 0, 6), c("4-3", 0, 6), c("3-4", 0, 6), c("0-6", 0, 6), c("0-7", 0, 6),
        c("1-5", 2, 6), c("2-6", 2, 6), c("1-2-3", 0, 6), c("1--3", 0, 6), c("5/2", 0, 12), c("6/10", 0, 12), c("5/7", 0, 12),
        c("12/5", 0, 12), c("13/5", 0, 12), c("2-10/4", 0, 12), c("2-10/8", 0, 12), c("2-10/9", 0, 12), c("2-10/100", 0, 12),
        c("10-20/2", 0, 59), c("10-20/3", 0, 59), c("1,3,5", 0, 59), c("5,3,1", 0, 59), c("1,1,1", 0, 59), c("1-5,3-8", 0, 59),
        c("*/30,15", 0, 59), c("*/30,0", 0, 59), c("1 ,2", 0, 59), c(" 1", 0, 59), c("1\n", 0, 59), c("a", 0, 59), c("1.5", 0, 59),
        c("4294967295", 0, 4294967295), c("4294967295", 4294967000, 4294967295), c("4294967000", 4294967000, 4294967295),
        c("4294966999", 4294967000, 4294967295), c("4294967296", 0, 59), c("99999999999", 0, 59),
        c("*/4294967295", 0, 100), c("*/4294967295", 4294967000, 4294967295), c("*/200", 4294967000, 4294967295),
        c("*/100", 4294967000, 4294967295), c("*/300", 4294967000, 4294967295), c("4294967200/100", 4294967000, 4294967295),
        c("4294967200/4294967295", 4294967000, 4294967295), c("4294967290-4294967295/3", 4294967000, 4294967295),
        c("4294967290-4294967295/4294967295", 4294967000, 4294967295), c("*/1", 4294966295, 4294967295),
        c("*", 0, 0), c("0", 0, 0), c("*/5", 0, 0),
    ]
}

const RANGES: &[(u32, u32)] = &[
    (0, 59), (0, 23), (1, 31), (1, 12), (0, 6), (0, 6), (1, 12), (5, 5), (0, 0), (10, 40), (4294966300, 4294967295), (4294967000, 4294967295),
    (4294967286, 4294967295),
];

fn value(rng: &mut Rng, lo: u32, hi: u32) -> u32 {
    match rng.below(40) {
        0 | 5 | 6 => lo,
        1 | 7 | 8 => hi,
        2 => lo.saturating_sub(1),
        3 => hi.saturating_add(1),
        4 => lo.saturating_add(1).min(hi),
        _ => lo + rng.below((hi - lo) as u64 + 1) as u32,
    }
}

fn stepv(rng: &mut Rng, lo: u32, hi: u32) -> String {
    match rng.below(30) {
        0 => "0".to_string(),
        1 => "4294967295".to_string(),
        2 => "00".to_string() + &rng.between(1, 9).to_string(),
        3 => (hi - lo + 1).to_string(),
        4 => (hi - lo).to_string(),
        5 => "1".to_string(),
        _ => rng.between(1, 20).to_string(),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let &(lo, hi) = rng.pick(RANGES);
    let n = rng.between(1, 3);
    let mut items: Vec<String> = Vec::new();
    for _ in 0..n {
        let base = match rng.below(4) {
            0 => "*".to_string(),
            1 => value(rng, lo, hi).to_string(),
            _ => format!("{}-{}", value(rng, lo, hi), value(rng, lo, hi)),
        };
        let mut it = if rng.chance(1, 2) { format!("{base}/{}", stepv(rng, lo, hi)) } else { base };
        match rng.below(40) {
            0 => it.push(','),
            1 => it = format!("+{it}"),
            2 => it.push_str("/2/3"),
            3 => it = it.replace('-', "--"),
            4 => it = " ".to_string() + &it,
            5 => it = String::new(),
            6 => it = it.replacen('*', "*-3", 1),
            _ => {}
        }
        items.push(it);
    }
    (items.join(","), lo, hi)
}
