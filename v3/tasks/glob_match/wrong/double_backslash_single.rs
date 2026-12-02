// Breaks: an escaped backslash is one pair, so a pattern ending in two backslashes is valid (this calls it dangling).
pub fn glob_match(pattern: &str, text: &str) -> Option<bool> {
    // Tokens: (is_star, is_any, literal char)
    let p: Vec<char> = pattern.chars().collect();
    let mut toks: Vec<(u8, char)> = Vec::new(); // 0 literal, 1 any one, 2 star
    let mut i = 0;
    while i < p.len() {
        match p[i] {
            '\\' => {
                if i + 1 >= p.len() || (p[i + 1] == '\\' && i + 2 >= p.len()) {
                    return None;
                }
                toks.push((0, p[i + 1]));
                i += 2;
            }
            '?' => {
                toks.push((1, '?'));
                i += 1;
            }
            '*' => {
                toks.push((2, '*'));
                i += 1;
            }
            c => {
                toks.push((0, c));
                i += 1;
            }
        }
    }
    let t: Vec<char> = text.chars().collect();
    // reach[j]: the tokens so far can match t[..j]
    let mut reach = vec![false; t.len() + 1];
    reach[0] = true;
    for &(kind, ch) in &toks {
        let mut next = vec![false; t.len() + 1];
        for j in 0..=t.len() {
            if kind == 2 {
                next[j] = reach[j] || (j > 0 && next[j - 1]);
            } else if j > 0 && reach[j - 1] {
                next[j] = kind == 1 || t[j - 1] == ch;
            }
        }
        reach = next;
    }
    Some(reach[t.len()])
}
