// Breaks: the pattern can have many stars, so the search must not take exponential time (this backtracks over every split).
fn go(p: &[char], t: &[char]) -> bool {
    match p.first() {
        None => t.is_empty(),
        Some('*') => (0..=t.len()).any(|k| go(&p[1..], &t[k..])),
        Some('?') => !t.is_empty() && go(&p[1..], &t[1..]),
        Some('\\') => t.first() == p.get(1) && !t.is_empty() && go(&p[2..], &t[1..]),
        Some(c) => t.first() == Some(c) && go(&p[1..], &t[1..]),
    }
}

pub fn glob_match(pattern: &str, text: &str) -> Option<bool> {
    let p: Vec<char> = pattern.chars().collect();
    let mut i = 0;
    while i < p.len() {
        if p[i] == '\\' {
            if i + 1 >= p.len() {
                return None;
            }
            i += 1;
        }
        i += 1;
    }
    let t: Vec<char> = text.chars().collect();
    Some(go(&p, &t))
}
