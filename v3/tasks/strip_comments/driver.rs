pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::strip_comments(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::strip_comments(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("strip_comments({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("a = 1; // note\nb = \"x//y\"; /* c */ d"), s("x /* never closed")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""), s("/"), s("//"), s("/*"), s("x/**/y"), s("x/*/y"), s("/*/ */"), s("/***/"), s("/* a */ /* b */"), s("a/*x*/b"),
        s("a // x\nb"), s("a // x"), s("a //"), s("a // x\n"), s("// a\n// b\nc"), s("/// doc\nx"), s("a /* x\ny */ b"),
        s("/* /* */ */"), s("/* // */ x"), s("// /* \n x */"), s("// /* \nx"), s("\"a\""), s("\"//\""), s("\"/*\" x */"),
        s("\"/* x */\""), s("\"a\\\"b\" // c"), s("\"a\\\\\" // c"), s("\"a\\\\\\\"// c\""), s("\""), s("\"abc"), s("\"abc\\"),
        s("\"abc\\\""), s("\"a\nb\" // c"), s("'//' x"), s("'\"' // c"), s("\"'\" // c"), s("a / b"), s("a /b/ c"), s("a * / b"),
        s("a /* b"), s("a /* b *"), s("a /* b */ */"), s("x /*\n*/ y"), s("x\r\n// c\r\ny"), s("caf\u{e9} // \u{e9}"),
        s("\u{20ac}/*\u{20ac}*/\u{20ac}"), s("\"\u{e9}\\\u{e9}\" //\u{20ac}"), s("a\"b\"c\"d"), s("\"a\"\"b\""), s("/*\"*/ \"x\""),
        s("\"/*\" /* \" */ \"*/\""), s("//\"\nx\""),
    ]
}

const PARTS: &[&str] = &[
    "a", "b1", " ", " ", "\n", "=", ";", "/", "*", "//", "/*", "*/", "\"", "\\", "\\\"", "\"s\"", "\"//\"", "\"/*\"", "\"*/\"",
    "\"a\\\"b\"", "\"\\\\\"", "'", "\u{e9}", "\u{20ac}", "\r", "/**/", "/*x*/", "// c\n", "/*/", "\"\n\"",
];

pub fn random_case(rng: &mut Rng) -> Input {
    let n = rng.below(12);
    let mut out = String::new();
    for _ in 0..n {
        out.push_str(rng.pick(PARTS));
    }
    if out.matches('"').count() % 2 == 1 && rng.chance(3, 4) {
        out.push('"');
    }
    (out,)
}
