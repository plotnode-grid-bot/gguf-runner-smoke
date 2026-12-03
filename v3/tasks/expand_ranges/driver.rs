pub type Input = (String, usize,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::expand_ranges(&i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::expand_ranges(&i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("expand_ranges({:?}, {:?})", i.0, i.1)
}

fn c(t: &str, m: usize) -> Input {
    (t.to_string(), m)
}

pub fn public_examples() -> Vec<Input> {
    vec![c("1-3,7,10-12", 100), c("5-3, 4,4", 3), c("5-3, 4,4", 2)]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        c("", 0), c("", 5), c("0", 0), c("0", 1), c("1,2,3", 3), c("1,2,3", 2), c("3,2,1", 3), c("1,1,1", 1),
        c("1,1,1", 0), c("2-4,3-5", 4), c("2-4,3-5", 3), c("5-2", 4), c("5-2", 3), c("6-6", 1), c("0007", 1),
        c("0000000000000000000005-6", 2), c("+1", 5), c("-1", 5), c("1-", 5), c("-3", 5), c("1--3", 5),
        c("1-2-3", 5), c(" 1 , 2 ", 5), c("2 - 4", 5), c("3 4", 5), c("1\t2", 5), c("\t1", 5), c("1,", 5),
        c(",1", 5), c("1,,3", 5), c(" ", 5), c("1, ,2", 5), c(",", 5), c("4294967295", 1), c("4294967296", 1),
        c("4294967294-4294967295", 2), c("4294967295-4294967294", 2), c("4294967294-4294967295", 1),
        c("0-4294967294", 10), c("1-4294967295", 1000000), c("4294967295-0", 3), c("99999999999999999999", 5),
        c("1.5", 5), c("a", 5), c("1;2", 5), c("1-3,x", 1), c("0-9,5-14", 15), c("0-9,5-14", 14),
        c("10-12,1-3,7", 7), c("10-12,1-3,7", 6), c("1-3,  ,", 1), c("\u{661}", 3), c("1-3\n", 5),
    ]
}

fn num(rng: &mut Rng) -> String {
    match rng.below(40) {
        0 => "4294967295".to_string(),
        1 => "4294967294".to_string(),
        2 => "4294967296".to_string(),
        3 | 4 | 5 => format!("00{}", rng.below(20)),
        6 | 7 | 8 => "0".to_string(),
        _ => rng.below(30).to_string(),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = rng.between(1, 5);
    let mut items: Vec<String> = Vec::new();
    for _ in 0..n {
        let mut it = if rng.chance(1, 2) { num(rng) } else { format!("{}-{}", num(rng), num(rng)) };
        match rng.below(150) {
            0 | 8 => it = format!(" {it}  "),
            1 | 9 => it = it.replacen('-', " - ", 1),
            2 => it = String::new(),
            3 => it = format!("+{it}"),
            4 => it = format!("{it}\t"),
            5 => it = format!("{it}-"),
            6 => it = format!("{it}x"),
            7 => it = "   ".to_string(),
            _ => {}
        }
        if rng.chance(1, 6) {
            it = format!(" {it}");
        }
        items.push(it);
    }
    let s = if rng.chance(1, 40) { String::new() } else { items.join(",") };
    let m = *rng.pick(&[0usize, 1, 2, 3, 5, 8, 12, 20, 40, 100, 1000, 100, 1000, 40, 100]);
    (s, m)
}
