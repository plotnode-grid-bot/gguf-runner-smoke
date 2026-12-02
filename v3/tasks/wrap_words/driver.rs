pub type Input = (String, usize);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::wrap_words(&i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::wrap_words(&i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("wrap_words({:?}, {})", i.0, i.1)
}

fn c(t: &str, w: usize) -> Input {
    (t.to_string(), w)
}

pub fn public_examples() -> Vec<Input> {
    vec![c("the quick brown fox", 10), c("ab\n\ncd", 5)]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        c("", 5),
        c("", 0),
        c("   ", 0),
        c("\n", 0),
        c("a", 0),
        c("   ", 3),
        c("\n", 3),
        c("a\n", 3),
        c("\na", 3),
        c("a\n\n", 3),
        c("abc", 3),
        c("abcd", 3),
        c("ab cd", 5),
        c("ab cd", 4),
        c("ab  cd", 5),
        c("  ab   cd  ", 5),
        c("a b c d e", 3),
        c("héllo wörld", 5),
        c("héllo wörld", 11),
        c("😀😀 😀", 4),
        c("日本語 テキスト", 4),
        c("a\tb c", 3),
        c("a\tb c", 5),
        c("a\rb c", 5),
        c("a\r\nb", 2),
        c("ab\ncd ef", 5),
        c("x y z", 1),
        c("xx y", 1),
        c("one two three four five six", 9),
    ]
}

const WORDS: &[&str] = &[
    "a", "an", "the", "cat", "word", "quick", "brown", "jumped", "elephant",
    "é", "héllo", "naïve", "日本", "😀", "😀😀😀", "a\tb", "x\ry", "z",
];

pub fn random_case(rng: &mut Rng) -> Input {
    let paras = if rng.chance(1, 2) { 1 } else { rng.between(1, 4) };
    let mut text = String::new();
    let mut longest = 0usize;
    for p in 0..paras {
        if p > 0 {
            text.push('\n');
        }
        let n = if rng.chance(1, 6) { 0 } else { rng.between(1, 7) };
        if rng.chance(1, 6) {
            text.push(' ');
        }
        for k in 0..n {
            if k > 0 {
                text.push_str(rng.pick(&[" ", " ", " ", "  ", "   "]));
            }
            let w = *rng.pick(WORDS);
            longest = longest.max(w.chars().count());
            text.push_str(w);
        }
        if rng.chance(1, 6) {
            text.push(' ');
        }
    }
    if rng.chance(1, 10) {
        text.push('\n');
    }
    let width = match rng.below(12) {
        0 => 0,
        1 | 2 => longest,
        3 => longest.saturating_sub(1),
        4 => longest + 1,
        _ => rng.between(1, 14) as usize,
    };
    (text, width)
}
