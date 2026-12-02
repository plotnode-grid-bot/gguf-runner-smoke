pub type Input = (String, i64);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::time_add(&i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::time_add(&i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("time_add({:?}, {})", i.0, i.1)
}

fn c(t: &str, m: i64) -> Input {
    (t.to_string(), m)
}

pub fn public_examples() -> Vec<Input> {
    vec![c("23:30", 45), c("00:10", -20)]
}

pub fn edge_cases() -> Vec<Input> {
    let (lo, hi) = (i64::MIN, i64::MAX);
    vec![
        c("00:00", 0),
        c("12:34", 0),
        c("23:59", 0),
        c("23:59", 1),
        c("23:59", 2),
        c("00:00", -1),
        c("00:00", 1439),
        c("00:00", 1440),
        c("00:00", -1440),
        c("00:00", -1441),
        c("00:00", -1439),
        c("12:00", 720),
        c("12:00", -720),
        c("12:00", -721),
        c("12:00", 719),
        c("12:00", 2880),
        c("00:30", -60),
        c("00:30", -30),
        c("00:30", -31),
        c("10:10", 10_000),
        c("10:10", -10_000),
        c("00:00", hi),
        c("23:59", hi),
        c("00:00", lo),
        c("23:59", lo),
        c("12:00", lo),
        c("00:00", lo + 1),
        c("23:59", lo + 1),
        c("00:00", hi - 1),
        c("09:05", 0),
        c("9:05", 0),
        c("09:5", 0),
        c("09:05 ", 0),
        c(" 09:05", 0),
        c("09:05:00", 0),
        c("0905", 0),
        c("09-05", 0),
        c("09.05", 0),
        c("09 05", 0),
        c("24:00", 0),
        c("24:01", 0),
        c("29:00", 0),
        c("99:99", 0),
        c("12:60", 0),
        c("12:99", 0),
        c("00:60", 5),
        c("+9:05", 0),
        c("-9:05", 0),
        c("ab:cd", 0),
        c("1a:00", 0),
        c("\u{663}9:05", 0),
        c("", 0),
        c(":", 0),
        c("::::: ", 0),
        c("\u{e9}:05", 0),
    ]
}

fn good_time(rng: &mut Rng) -> String {
    let h = *rng.pick(&[0u64, 1, 9, 10, 12, 22, 23]);
    let h = if rng.chance(1, 2) { rng.below(24) } else { h };
    let m = if rng.chance(1, 2) { rng.below(60) } else { *rng.pick(&[0u64, 1, 9, 10, 30, 58, 59]) };
    format!("{:02}:{:02}", h, m)
}

fn bad_time(rng: &mut Rng) -> String {
    match rng.below(14) {
        0 => format!("{}:{:02}", rng.below(10), rng.below(60)),
        1 => format!("{:02}:{}", rng.below(24), rng.below(10)),
        2 => format!("{:02}:{:02}", rng.between(24, 99), rng.below(60)),
        3 => format!("{:02}:{:02}", rng.below(24), rng.between(60, 99)),
        4 => "24:00".to_string(),
        5 => format!("{:02}:{:02} ", rng.below(24), rng.below(60)),
        6 => format!(" {:02}:{:02}", rng.below(24), rng.below(60)),
        7 => format!("{:02}-{:02}", rng.below(24), rng.below(60)),
        8 => format!("{:02}:{:02}:00", rng.below(24), rng.below(60)),
        9 => format!("+{}:{:02}", rng.below(10), rng.below(60)),
        10 => format!("{:02}:{:02}", rng.below(24), rng.below(60)).replace(':', ""),
        11 => format!("{}x:{:02}", rng.below(2), rng.below(60)),
        12 => "".to_string(),
        _ => format!("\u{663}{}:{:02}", rng.below(10), rng.below(60)),
    }
}

fn minutes(rng: &mut Rng) -> i64 {
    match rng.below(9) {
        0 => 0,
        1 => rng.between_i64(-3, 3),
        2 => rng.between_i64(-100, 100),
        3 => 1440 * rng.between_i64(-5, 5) + rng.between_i64(-2, 2),
        4 => rng.between_i64(-5000, 5000),
        5 => rng.between_i64(-3_000_000_000_000, 3_000_000_000_000),
        6 => i64::MAX - rng.below(2000) as i64,
        7 => i64::MIN + rng.below(2000) as i64,
        _ => (rng.next_u64() as i64) >> rng.below(64),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let t = if rng.chance(1, 8) { bad_time(rng) } else { good_time(rng) };
    (t, minutes(rng))
}
