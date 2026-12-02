pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::eval_rpn(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::eval_rpn(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("eval_rpn({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("3 4 + 2 *"), s("7 -2 /")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""),
        s("   \t\n"),
        s("0"),
        s("-5"),
        s("5 -"),
        s("+"),
        s("1 +"),
        s("1 2"),
        s("1 2 3 + "),
        s("1 2 + +"),
        s("7 2 -"),
        s("2 7 -"),
        s("-7 2 /"),
        s("-7 -2 /"),
        s("1 0 /"),
        s("0 0 /"),
        s("0 5 /"),
        s("-9223372036854775808 -1 /"),
        s("-9223372036854775808 1 /"),
        s("-9223372036854775808 -1 *"),
        s("9223372036854775807 1 +"),
        s("9223372036854775807 -1 -"),
        s("-9223372036854775808 1 -"),
        s("-9223372036854775808 -1 +"),
        s("9223372036854775807 2 *"),
        s("9223372036854775808"),
        s("-9223372036854775809"),
        s("-9223372036854775808"),
        s("+3"),
        s("3 +4 +"),
        s("007"),
        s("-007 1 +"),
        s("0 -0 +"),
        s("-0"),
        s("00"),
        s("--1"),
        s("1 - 1"),
        s("1.5 2 +"),
        s("1e3"),
        s("1\t2\n+\r\n"),
        s("1  2   +"),
        s("1 2 +\u{b}"),
        s("1\u{b}2 +"),
        s("1 2 \u{663} +"),
        s("2 3 4 * +"),
        s("2 3 + 4 *"),
        s("100 7 / 3 -"),
        s("1 2 x"),
        s("1 2 ++"),
    ]
}

fn num(rng: &mut Rng) -> String {
    let v: i64 = match rng.below(9) {
        0 => 0,
        1 => 1,
        2 => -1,
        3 | 4 => rng.between_i64(-20, 20),
        5 => i64::MAX - rng.below(3) as i64,
        6 => i64::MIN + rng.below(3) as i64,
        7 => rng.between_i64(-3_000_000_000, 3_000_000_000),
        _ => (rng.next_u64() as i64) >> rng.below(64),
    };
    v.to_string()
}

const BAD: &[&str] = &[
    "+3", "007", "-0", "-007", "x", "9223372036854775808", "-9223372036854775809",
    "1e3", "--1", "3.0", "00", "\u{663}", "1_0", "0x10", "+", "1-",
];

pub fn random_case(rng: &mut Rng) -> Input {
    let leaves = rng.below(5) as usize + 1;
    let mut toks: Vec<String> = Vec::new();
    let (mut left, mut ops_left, mut depth) = (leaves, leaves - 1, 0usize);
    while left > 0 || ops_left > 0 {
        if depth < 2 || ops_left == 0 || (left > 0 && rng.chance(1, 2)) {
            toks.push(num(rng));
            left -= 1;
            depth += 1;
        } else {
            let op = *rng.pick(&["+", "-", "*", "/", "/", "*"]);
            toks.push(op.to_string());
            ops_left -= 1;
            depth -= 1;
        }
    }
    if rng.chance(1, 3) {
        let at = rng.below(toks.len() as u64) as usize;
        match rng.below(6) {
            0 => {
                toks.remove(at);
            }
            1 => toks.push(num(rng)),
            2 => toks.push(rng.pick(&["+", "-", "*", "/"]).to_string()),
            3 => {
                let idx: Vec<usize> = (0..toks.len())
                    .filter(|&k| toks[k].len() > 1 || toks[k].as_bytes()[0].is_ascii_digit())
                    .collect();
                if !idx.is_empty() {
                    let k = *rng.pick(&idx);
                    toks[k] = rng.pick(BAD).to_string();
                }
            }
            4 => toks.insert(at, rng.pick(BAD).to_string()),
            _ => {
                toks.clear();
                if rng.chance(1, 2) {
                    toks.push(num(rng));
                }
            }
        }
    }
    let mut out = String::new();
    if rng.chance(1, 6) {
        out.push_str(rng.pick(&[" ", "\t", "\n", "  "]));
    }
    for (k, t) in toks.iter().enumerate() {
        if k > 0 {
            out.push_str(rng.pick(&[" ", " ", " ", " ", "  ", "\t", "\n", "\r\n"]));
        }
        out.push_str(t);
    }
    if rng.chance(1, 6) {
        out.push_str(rng.pick(&[" ", "\t", "\n", "\r\n"]));
    }
    (out,)
}
