pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::mask_secret(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::mask_secret(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("mask_secret({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("key=abcd1234efgh5678 user=alice"), s("password: hunter2hunter2")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""), s(" "), s("a"), s("abcd1234"), s("abcd123"), s("abcd12345"), s("12345678"), s("1234567"), s("123456789"),
        s("abcdefgh"), s("abcdefghijk"), s("abcdefghijkl"), s("abcdefghijklm"), s("ABCDEFGHIJK"), s("ABCDEFGHIJKL"),
        s("abcdefg1"), s("abcdefg_"), s("abcdef-h"), s("abc-defg"), s("a-b-c-d-e-f"), s("_______"), s("________"), s("--------"),
        s("wordword"), s("passwords"), s("password1"), s("secret_key"), s("my-secret-key"), s("x abcd1234 y"), s(" abcd1234 "),
        s("abcd1234,efgh5678"), s("abcd1234.efgh5678"), s("a=abcd1234\n"), s("abcd1234\tefgh5678"), s("token:abcd1234"),
        s("user@example.com"), s("id=1234567 id=12345678"), s("\u{e9}\u{e9}\u{e9}\u{e9}\u{e9}\u{e9}\u{e9}\u{e9}"),
        s("\u{e9}\u{e9}\u{e9}\u{e9}\u{e9}\u{e9}\u{e9}"), s("\u{e9}\u{e9}\u{e9}\u{e9}\u{e9}\u{e9}\u{e9}1"),
        s("caf\u{e9}1234"), s("caf\u{e9}123"), s("\u{65e5}\u{672c}\u{8a9e}\u{306e}\u{6587}\u{5b57}\u{5217}12"),
        s("\u{65e5}\u{672c}\u{8a9e}\u{306e}\u{6587}\u{5b57}\u{5217}\u{3067}\u{3059}\u{3088}\u{306d}"),
        s("\u{65e5}\u{672c}\u{8a9e}\u{306e}\u{6587}\u{5b57}\u{5217}\u{3067}\u{3059}"), s("\u{663}\u{663}\u{663}\u{663}\u{663}\u{663}\u{663}\u{663}"),
        s("abcd\u{20ac}1234"), s("abcd1234\u{20ac}"), s("\u{20ac}abcd1234"), s("ab cd ef gh ij kl"), s("abcdefgh ijklmnop"),
        s("abcdefgh1 ijklmnop2"), s("a1b2c3d4e5f6g7h8"), s("-abcdefg"), s("abcdefg-"), s("tab\tabcdefgh1"), s("x=abcdefgh1,y=12345678,z=abc"),
    ]
}

const POOL: &[&str] = &[
    "a", "b", "Z", "q", "7", "0", "9", "_", "-", "\u{e9}", "\u{fc}", "\u{65e5}", "\u{3b1}", "\u{663}", "\u{20ac}",
];
const SEPS: &[&str] = &[" ", " ", "=", ":", ",", ".", "/", "@", "\t", "  ", "\u{20ac}", "\u{a0}", "!"];

fn token(rng: &mut Rng) -> String {
    let len = *rng.pick(&[1usize, 3, 4, 5, 7, 8, 8, 9, 11, 11, 12, 12, 13, 16, 20]);
    let letters = rng.chance(2, 5);
    let mut out = String::new();
    for _ in 0..len {
        if letters {
            out.push_str(rng.pick(&["a", "b", "Z", "q", "\u{e9}", "\u{fc}", "\u{65e5}", "\u{3b1}"]));
        } else {
            out.push_str(rng.pick(POOL));
        }
    }
    out
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = rng.below(5);
    let mut out = String::new();
    if rng.chance(1, 6) {
        out.push_str(rng.pick(SEPS));
    }
    for k in 0..n {
        if k > 0 {
            out.push_str(rng.pick(SEPS));
        }
        out.push_str(&token(rng));
    }
    if rng.chance(1, 6) {
        out.push_str(rng.pick(SEPS));
    }
    (out,)
}
