pub type Input = (String, String);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::glob_match(&i.0, &i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::glob_match(&i.0, &i.1))
}

pub fn show(i: &Input) -> String {
    format!("glob_match({:?}, {:?})", i.0, i.1)
}

fn c(p: &str, t: &str) -> Input {
    (p.to_string(), t.to_string())
}

pub fn public_examples() -> Vec<Input> {
    vec![c("a*c", "abbc"), c("a?c", "ac"), c("\\*x", "*x"), c("ab\\", "zzz")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        c("", ""),
        c("", "a"),
        c("a", ""),
        c("*", ""),
        c("**", ""),
        c("*", "abc"),
        c("?", ""),
        c("?", "a"),
        c("?", "ab"),
        c("??", "a"),
        c("*?", ""),
        c("*?", "a"),
        c("?*", "a"),
        c("a*", "a"),
        c("*a", "a"),
        c("*a", "ba"),
        c("*a", "ab"),
        c("a*a", "a"),
        c("a*a", "aa"),
        c("a*b*c", "aXbYc"),
        c("a*b*c", "acb"),
        c("*ab*", "xxabxx"),
        c("*ab", "aab"),
        c("*ab", "abb"),
        c("*a*a*a*a*a*b", "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"),
        c("*a*a*a*a*a*a*a*a*b", "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"),
        c("\\", ""),
        c("\\", "\\"),
        c("a\\", "a"),
        c("a\\", "b"),
        c("b\\", "a"),
        c("x*\\", "yyy"),
        c("\\\\", "\\"),
        c("\\\\", "\\\\"),
        c("\\\\\\", "\\"),
        c("\\\\\\\\", "\\\\"),
        c("\\*", "*"),
        c("\\*", "a"),
        c("\\*", ""),
        c("\\?", "?"),
        c("\\?", "a"),
        c("\\a", "a"),
        c("\\a", "\\a"),
        c("\\\\*", "\\abc"),
        c("\\**", "*abc"),
        c("a\\*b", "a*b"),
        c("a\\*b", "aXb"),
        c("a\\*b", "ab"),
        c("?", "é"),
        c("?", "€"),
        c("é*", "éé"),
        c("??", "é€"),
        c("\\é", "é"),
        c("A", "a"),
        c("a?c", "a\nc"),
        c("*", "\\"),
    ]
}

const PAT: &[&str] = &[
    "a", "b", "*", "?", "\\*", "\\?", "\\\\", "\\a", "é", "**", "ab", "*a", "?b",
];
const TXT: &[&str] = &["a", "b", "*", "?", "\\", "é", "ab", "ba", "A", "€"];

pub fn random_case(rng: &mut Rng) -> Input {
    let mut pat = String::new();
    for _ in 0..rng.below(6) {
        pat.push_str(rng.pick(PAT));
    }
    let mut text = String::new();
    if rng.chance(1, 2) {
        // Build a text that the pattern really matches, then maybe disturb it.
        let chars: Vec<char> = pat.chars().collect();
        let mut i = 0;
        while i < chars.len() {
            match chars[i] {
                '\\' if i + 1 < chars.len() => {
                    text.push(chars[i + 1]);
                    i += 1;
                }
                '*' => {
                    for _ in 0..rng.below(3) {
                        text.push_str(rng.pick(TXT));
                    }
                }
                '?' => text.push_str(rng.pick(TXT)),
                '\\' => {}
                ch => text.push(ch),
            }
            i += 1;
        }
        if rng.chance(1, 3) {
            match rng.below(4) {
                0 => text.push_str(rng.pick(TXT)),
                1 => {
                    text.pop();
                }
                2 => text.insert_str(0, rng.pick(TXT)),
                _ => {
                    let n = text.chars().count();
                    if n > 0 {
                        let skip = rng.below(n as u64) as usize;
                        text = text.chars().enumerate().filter(|(k, _)| *k != skip).map(|(_, ch)| ch).collect();
                    }
                }
            }
        }
    } else {
        for _ in 0..rng.below(7) {
            text.push_str(rng.pick(TXT));
        }
    }
    if rng.chance(1, 8) {
        pat.push('\\');
    }
    (pat, text)
}
