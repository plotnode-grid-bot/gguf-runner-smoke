pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::unescape(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::unescape(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("unescape({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("a\\tb\\x41"), s("\\x4"), s("\\x7f"), s("\\x80")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""),
        s("plain"),
        s("é€ plain \"q\" \n real"),
        s("\\"),
        s("a\\"),
        s("\\\\"),
        s("\\\\\\"),
        s("\\\\\\\\"),
        s("\\n"),
        s("\\t"),
        s("\\\""),
        s("\\n\\t\\\\\\\""),
        s("\\r"),
        s("\\0"),
        s("\\a"),
        s("\\u0041"),
        s("\\ "),
        s("\\'"),
        s("\\/"),
        s("\\N"),
        s("\\T"),
        s("\\é"),
        s("\\x"),
        s("\\x0"),
        s("\\x00"),
        s("\\x0a"),
        s("\\x0A"),
        s("\\x09"),
        s("\\x22"),
        s("\\x5c"),
        s("\\x5cn"),
        s("\\x5c\\x6e"),
        s("\\x41\\x42\\x43"),
        s("\\x41B"),
        s("\\x414"),
        s("\\x7F"),
        s("\\x7e"),
        s("\\x81"),
        s("\\xFF"),
        s("\\xff"),
        s("\\xFf"),
        s("\\x100"),
        s("\\xg0"),
        s("\\x0g"),
        s("\\xzz"),
        s("\\x+1"),
        s("\\x-1"),
        s("\\x 1"),
        s("\\x1 "),
        s("\\x1"),
        s("\\x1\\n"),
        s("\\xé1"),
        s("\\x1é"),
        s("\\xéé"),
        s("\\x€"),
        s("\\X41"),
        s("\\x{41}"),
        s("a\\x41"),
        s("\\x41\\"),
        s("\\x41\\q"),
        s("é\\x41é"),
        s("\\\\x41"),
        s("\\\\n"),
    ]
}

const PLAIN: &[&str] = &["a", "bc", " ", "é", "€", "\"", "\n", "\t", "x", "0", "/", "'", "xyz"];
const GOOD: &[&str] = &[
    "\\n", "\\t", "\\\\", "\\\"", "\\x00", "\\x41", "\\x7f", "\\x7F", "\\x0a", "\\x5c", "\\x22", "\\xaB", "\\x1f", "\\x20",
];
const BAD: &[&str] = &[
    "\\", "\\r", "\\0", "\\u0041", "\\ ", "\\x", "\\x4", "\\x80", "\\xff", "\\xFF", "\\x8f", "\\xg1", "\\x1g", "\\x+1",
    "\\x-1", "\\x 4", "\\xé1", "\\x1é", "\\X41", "\\é", "\\x100", "\\xA", "\\xa\\n", "\\x{41}",
];

pub fn random_case(rng: &mut Rng) -> Input {
    let n = rng.below(6);
    let mut text = String::new();
    for _ in 0..n {
        match rng.below(5) {
            0 | 1 => text.push_str(rng.pick(PLAIN)),
            2 | 3 => text.push_str(rng.pick(GOOD)),
            _ => {
                let h = rng.below(256);
                text.push_str(&format!("\\x{:02x}", h));
            }
        }
    }
    if rng.chance(1, 3) {
        let at: Vec<usize> = (0..=text.len()).filter(|&k| text.is_char_boundary(k)).collect();
        let k = *rng.pick(&at);
        text.insert_str(k, rng.pick(BAD));
    }
    (text,)
}
