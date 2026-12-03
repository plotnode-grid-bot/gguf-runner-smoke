pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::title_case(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::title_case(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("title_case({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("the lord OF the rings"), s("war and peace"), s("TO"), s("to")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""), s(" "), s("  "), s("a"), s("A"), s("the"), s("The the"), s("the the the"), s("of mice and men"),
        s("tale of two cities"), s("what to do"), s("what to do to"), s("to be or not to be"), s("  the  end  "),
        s("  of  the  "), s("a  b"), s("the end of the"), s("an apple a day"), s("AN"), s("An an AN"), s("THE rain in SPAIN"),
        s("iPhone and iPad"), s("mcDonald of the clans"), s("nasa and NASA"), s("x of Y"), s("a-b"), s("a-B"), s("A-b"),
        s("state-of-the-art design"), s("the state-of-the-art"), s("-"), s("--"), s("-x"), s("x-"), s("a--b"), s("-a-"),
        s("up-to-date by-law"), s("by-law by"), s("TO-DO list"), s("to-do list"), s("X-ray of the heart"), s("the x-RAY"),
        s("3rd of may"), s("'tis the season"), s("the 'end'"), s("and 1 or 2"), s("in the 1990s"), s("hello,world of code"),
        s("the end."), s("a.b of c.d"), s("tHe of"), s("oF the"), s("the   of   the"), s("on"), s("on on"),
        s("of the people, by the people, for the people"), s("Of The People"), s("peAce and war"), s("wAr"),
    ]
}

const WORDS: &[&str] = &[
    "the", "of", "and", "a", "to", "in", "or", "by", "an", "at", "but", "for", "on", "as", "war", "peace", "rust", "code",
    "The", "OF", "And", "TO", "iPhone", "NASA", "mcDonald", "state-of-the-art", "up-to-date", "a-B", "x-ray", "X-ray", "-",
    "a--b", "to-do", "TO-DO", "3rd", "'tis", "end.", "hello", "WORLD", "wOrld", "Hello", "by-law", "of-", "-the", "",
];

pub fn random_case(rng: &mut Rng) -> Input {
    let n = rng.below(7);
    let mut out = String::new();
    if rng.chance(1, 10) {
        out.push(' ');
    }
    for k in 0..n {
        if k > 0 {
            out.push_str(rng.pick(&[" ", " ", " ", " ", "  ", "   "]));
        }
        out.push_str(rng.pick(WORDS));
    }
    if rng.chance(1, 10) {
        out.push(' ');
    }
    (out,)
}
