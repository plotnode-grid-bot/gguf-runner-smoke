pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::quote_brackets(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::quote_brackets(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("quote_brackets({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("a(b[c]d)e"), s("(]"), s("( \" ) \" )")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""),
        s("abc"),
        s("()[]{}"),
        s("{[()]}"),
        s("("),
        s(")"),
        s("{"),
        s("([)]"),
        s("(}"),
        s("\"(\""),
        s("(\"\")"),
        s("(\")\")"),
        s("(\""),
        s("\""),
        s("\"\\\"\""),
        s("\"\\\""),
        s("{\\}"),
        s("{\\}}"),
        s("\\("),
        s("\\\\("),
        s("\\\\()"),
        s("\\\"("),
        s("\\\")"),
        s("()\\"),
        s("(\\"),
        s("\"abc\\"),
        s("'('"),
        s("'(')"),
        s("('\")\"')"),
        s("\"\\\\\"()"),
        s("[{]}"),
        s("((((((((((()))))))))))"),
        s("é(ü)"),
    ]
}

const PLAIN: &[char] = &['a', 'b', ' ', '\'', 'x', 'é'];
const ANY: &[char] = &['(', ')', '[', ']', '{', '}', '"', '\\', 'a', '\'', ' '];

fn item(rng: &mut Rng, depth: u32, out: &mut String) {
    match rng.below(if depth > 3 { 3 } else { 5 }) {
        0 => out.push(*rng.pick(PLAIN)),
        1 => {
            // A quoted span whose body may hold brackets and escapes.
            out.push('"');
            for _ in 0..rng.below(4) {
                if rng.chance(1, 3) {
                    out.push('\\');
                    out.push(*rng.pick(ANY));
                } else {
                    let c = *rng.pick(ANY);
                    if c == '"' || c == '\\' {
                        out.push('x');
                    } else {
                        out.push(c);
                    }
                }
            }
            out.push('"');
        }
        2 => {
            out.push('\\');
            out.push(*rng.pick(ANY));
        }
        _ => {
            let (o, c) = *rng.pick(&[('(', ')'), ('[', ']'), ('{', '}')]);
            out.push(o);
            for _ in 0..rng.below(3) {
                item(rng, depth + 1, out);
            }
            out.push(c);
        }
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let mut out = String::new();
    for _ in 0..rng.between(1, 4) {
        item(rng, 0, &mut out);
    }
    if rng.chance(3, 4) {
        // One small change, which often breaks the balance.
        let mut chars: Vec<char> = out.chars().collect();
        let special: Vec<usize> = (0..chars.len()).filter(|&k| "()[]{}\"\\".contains(chars[k])).collect();
        let closers: Vec<usize> = (0..chars.len()).filter(|&k| ")]}".contains(chars[k])).collect();
        match rng.below(5) {
            0 if !special.is_empty() => {
                let k = *rng.pick(&special);
                chars.remove(k);
            }
            1 if !closers.is_empty() => {
                // A closer of the wrong kind.
                let k = *rng.pick(&closers);
                let now = chars[k];
                let others: Vec<char> = ")]}".chars().filter(|&c| c != now).collect();
                chars[k] = *rng.pick(&others);
            }
            2 => chars.push('\\'),
            _ => {
                let k = rng.below(chars.len() as u64 + 1) as usize;
                chars.insert(k, *rng.pick(&['(', ')', '[', ']', '{', '}', '"', '\\', '\'']));
            }
        }
        out = chars.into_iter().collect();
    }
    (out,)
}
