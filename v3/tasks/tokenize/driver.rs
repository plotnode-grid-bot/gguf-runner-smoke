pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::tokenize(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::tokenize(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("tokenize({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("let x1 = 42;"), s("a>=b"), s("x = 07")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""),
        s("   "),
        s("0"),
        s("00"),
        s("01"),
        s("65535"),
        s("65536"),
        s("99999"),
        s("100000"),
        s("4294967296"),
        s("18446744073709551616"),
        s("123456789012345678901234567890"),
        s("12ab"),
        s("1_"),
        s("1 a"),
        s("a1"),
        s("_"),
        s("__x_9"),
        s("let"),
        s("Let"),
        s("FN"),
        s("fn return lets"),
        s("returnx"),
        s("a\tb"),
        s("a\nb"),
        s("!"),
        s("!="),
        s("! ="),
        s("a!b"),
        s("->"),
        s("-->"),
        s("<=>"),
        s("==="),
        s("=!="),
        s("x-1"),
        s("1.5"),
        s("é"),
        s("a é"),
        s("f(a,b){return a*b;}"),
        s("x = 65535 + 1"),
        s("y=07"),
        s("z #"),
    ]
}

const NUMS: &[&str] = &[
    "0", "7", "42", "65535", "65536", "99999", "100000", "007", "00", "01", "10",
    "4294967296", "18446744073709551616", "999999999999",
];
const WORDS: &[&str] = &[
    "let", "fn", "return", "Let", "FN", "Return", "lets", "letx", "x", "_", "_a1", "x9", "fn_", "y",
];
const OPS: &[&str] = &[
    "+", "-", "*", "/", "<", ">", "=", "(", ")", "{", "}", ";", ",", "==", "!=", "<=", ">=", "->", "!",
];
const BAD: &[&str] = &["\t", "\n", "!", "#", ".", "é", "€", "\"", "$", "\r"];

pub fn random_case(rng: &mut Rng) -> Input {
    let n = rng.below(8);
    let mut out = String::new();
    for k in 0..n {
        if k > 0 {
            // Usually a space; sometimes glue tokens together.
            out.push_str(rng.pick(&[" ", " ", " ", "", "", "  "]));
        }
        let piece = match rng.below(9) {
            0 | 1 => rng.pick(NUMS).to_string(),
            2 => rng.below(70000).to_string(),
            3 | 4 | 5 => rng.pick(WORDS).to_string(),
            _ => rng.pick(OPS).to_string(),
        };
        out.push_str(&piece);
    }
    if rng.chance(1, 6) {
        // One character that is never allowed.
        let bytes: Vec<usize> = (0..=out.len()).filter(|&k| out.is_char_boundary(k)).collect();
        let at = *rng.pick(&bytes);
        out.insert_str(at, rng.pick(BAD));
    }
    if rng.chance(1, 8) {
        out.insert(0, ' ');
    }
    (out,)
}
