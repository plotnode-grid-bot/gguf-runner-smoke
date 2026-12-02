pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::find_balanced(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::find_balanced(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("find_balanced({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("f(a, [b]) {c}"), s("x = \"(\" + (y)"), s("(]")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""), s("abc"), s("()"), s("[]"), s("{}"), s("("), s(")"), s("(()"), s("())"), s("(a"), s("a)"), s(")("), s("]["), s("(a]"), s("[)"),
        s("{)"), s("([)]"), s("([])"), s("{[()]}"), s("{[(]}"), s("{[()}]"), s("(()())"), s("(())()"), s("()()"), s("a()b()"), s("a(b)c(d)"),
        s("a)b(c)"), s("a]b(c)"), s("(a]b)"), s("x ( y ) z"), s("\"()\""), s("\"(\" ()"), s("\")\" ()"), s("(\")\")"), s("(\"(\")"), s("(\"]\")"),
        s("(\"\\\"\")"), s("(\"\\\")\")"), s("(\"\\\\\")"), s("(\"\\\\\"))"), s("(\"\\\\\") )"), s("(\"\\\\\\\")\")"), s("\"abc"), s("(\"abc"), s("(\"abc)"),
        s("\"abc)"), s("\"abc\" (x"), s("\"a\" \"b\" (c)"), s("\"a\\\" (b)\" (c)"), s("\"a\\\\\" (b)"), s("a\\(b)"), s("a\\\"(b)"), s("'('(b)"),
        s("'(' (b)"), s("\u{e9}(a)"), s("(\u{e9})"), s("(\u{20ac})\u{20ac}"), s("\u{20ac}\u{20ac}[\u{e9}\"]\"]"), s("\"\u{e9}\" (x)"), s("(\"\u{e9}\\\u{e9}\")"),
        s("\"\\"), s("(\"\\"), s("{\"}\"}"), s("{\"}\""), s("[[[[]]]]"), s("[[[[]]]"), s("[[[[]]]]]"), s("(\n)"), s("(a\tb)"), s("(a)(b"), s("(a)b)"),
        s("\"\"()"), s("\"\"\"()\"\"\""), s("(\"\"\"\")"),
    ]
}

const PARTS: &[&str] = &[
    "a", "b", " ", "(", ")", "[", "]", "{", "}", "(", ")", "\"", "\"", "\\", "\\\"", "\"(\"", "\")\"", "\"]\"", "'", "\u{e9}", "\u{20ac}", "x=", "\"s\"",
    "\"a\\\"b\"", "\"\\\\\"", "()", "[]", "{}", "(x)", "[y]", "{z}",
];

pub fn random_case(rng: &mut Rng) -> Input {
    let mut out = String::new();
    if rng.chance(2, 3) {
        // A mostly well-formed text: noise, a balanced group with strings inside, noise.
        for _ in 0..rng.below(3) {
            out.push_str(rng.pick(&["a", " ", "\"(\"", "\"x\\\"y)\"", "\u{e9}", "'", "\\"]));
        }
        let mut stack: Vec<char> = Vec::new();
        for _ in 0..rng.between(1, 7) {
            if stack.is_empty() || rng.chance(1, 2) {
                let o = *rng.pick(&['(', '[', '{']);
                stack.push(o);
                out.push(o);
            } else {
                let o = stack.pop().unwrap();
                out.push(match o { '(' => ')', '[' => ']', _ => '}' });
            }
            out.push_str(rng.pick(&["", "", "a", " ", "\"(\"", "\"]\"", "\"a\\\"}\"", "\u{20ac}"]));
        }
        while let Some(o) = stack.pop() {
            let c = match o { '(' => ')', '[' => ']', _ => '}' };
            out.push(if rng.chance(1, 12) { *rng.pick(&[')', ']', '}']) } else { c });
        }
        for _ in 0..rng.below(3) {
            out.push_str(rng.pick(PARTS));
        }
    } else {
        for _ in 0..rng.below(10) {
            out.push_str(rng.pick(PARTS));
        }
    }
    (out,)
}
