pub type Input = (String, String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::compare_natural(&i.0, &i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::compare_natural(&i.0, &i.1))
}

pub fn show(i: &Input) -> String {
    format!("compare_natural({:?}, {:?})", i.0, i.1)
}

fn c(a: &str, b: &str) -> Input {
    (a.to_string(), b.to_string())
}

pub fn public_examples() -> Vec<Input> {
    vec![c("file2", "file10"), c("x007y", "x7y"), c("a01b", "a1c"), c("a2", "a10")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        c("", ""), c("", "a"), c("a", ""), c("", "0"), c("a", "a"), c("a", "b"), c("B", "a"), c("a", "B"), c("1", "a"),
        c("a", "1"), c("1", "-"), c("-", "1"), c("~", "1"), c("a1", "a"), c("a", "a1"), c("a1", "ab"), c("ab", "a1"),
        c("9", "10"), c("10", "9"), c("10", "10"), c("10", "010"), c("010", "10"), c("0", "00"), c("00", "0"), c("0", "000"),
        c("0", "1"), c("00", "1"), c("007", "7"), c("7", "007"), c("0a", "00a"), c("a0b", "a00b"), c("a00b", "a0b"),
        c("a01b", "a1b"), c("a1b", "a01b"), c("a01b", "a1d"), c("a1c", "a01b"), c("a01b02", "a1b2"), c("a01b2", "a1b02"),
        c("a1b02", "a01b2"), c("a01", "a1b"), c("a1b", "a01"), c("a001", "a01"), c("a1", "a01c"), c("01a", "1"),
        c("1", "01a"), c("01", "1a"), c("1a", "01"), c("00001", "2"), c("2", "00001"), c("0000", "00"), c("0000", ""),
        c("18446744073709551615", "18446744073709551616"), c("18446744073709551616", "18446744073709551615"),
        c("340282366920938463463374607431768211456", "340282366920938463463374607431768211455"),
        c("340282366920938463463374607431768211455", "340282366920938463463374607431768211456"),
        c("99999999999999999999999999999999999999999", "100000000000000000000000000000000000000000"),
        c("99999999999999999999999999999999999999999", "99999999999999999999999999999999999999999"),
        c("000000000000000000000000000000000000000000001", "1"), c("a000000000000000000000000000000000000000005", "a5b"),
        c("img12.png", "img2.png"), c("img2.png", "img12.png"), c("img02.png", "img2.png"), c("v1.10", "v1.9"), c("v1.9", "v1.10"),
        c("A1", "a1"), c("a1", "A1"), c("1a", "1A"), c("x-1", "x-01"), c("a\tb", "a"), c("a", "a\nb"), c("\u{e9}", "\u{e9}"), c("a", "\u{7f}"), c("~", "~"), c(" ", " "), c("a\u{0}", "a"), c("x 1", "x1"), c("a  1", "a 1"),
    ]
}

const PIECES: &[&str] = &[
    "a", "b", "A", "x", "-", " ", ".", "0", "00", "000", "1", "01", "001", "2", "9", "10", "010", "12", "012", "99", "100",
    "18446744073709551616", "018446744073709551616", "340282366920938463463374607431768211456", "1000000000000000000000",
];

fn build(rng: &mut Rng, n: u64) -> String {
    let mut out = String::new();
    for _ in 0..n {
        out.push_str(rng.pick(PIECES));
    }
    out
}

fn mutate(rng: &mut Rng, base: &str) -> String {
    // A copy that differs by leading zeros, a small change, or nothing.
    let mut out = String::new();
    let mut prev_digit = false;
    for ch in base.chars() {
        if ch.is_ascii_digit() && !prev_digit && rng.chance(1, 3) {
            out.push('0');
        }
        prev_digit = ch.is_ascii_digit();
        out.push(ch);
    }
    match rng.below(8) {
        0 => out.push(*rng.pick(&['a', '1', '0', 'b'])),
        1 => {
            out.pop();
        }
        2 => out.insert(0, 'a'),
        _ => {}
    }
    out
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = rng.between(0, 5);
    let a = build(rng, n);
    let b = if rng.chance(3, 4) { mutate(rng, &a) } else { let m = rng.between(0, 5); build(rng, m) };
    let (mut a, mut b) = (a, b);
    if rng.chance(1, 40) {
        a.push(*rng.pick(&['\t', '\n', '\u{e9}', '\u{7f}', '\r']));
    } else if rng.chance(1, 40) {
        b.insert(0, *rng.pick(&['\t', '\u{e9}', '\u{0}']));
    }
    (a, b)
}
