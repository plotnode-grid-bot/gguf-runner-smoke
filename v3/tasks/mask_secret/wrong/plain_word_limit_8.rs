// Breaks: words of 8 to 11 letters are plain words and stay.
fn flush(tok: &mut Vec<char>, out: &mut String) {
    let n = tok.len();
    let plain_word = tok.iter().all(|c| c.is_alphabetic()) && n < 8;
    if n >= 8 && !plain_word {
        out.extend(std::iter::repeat('*').take(n - 4));
        out.extend(&tok[n - 4..]);
    } else {
        out.extend(tok.iter());
    }
    tok.clear();
}

pub fn mask_secret(line: &str) -> String {
    let mut out = String::new();
    let mut tok: Vec<char> = Vec::new();
    for c in line.chars() {
        if c.is_alphanumeric() || c == '_' || c == '-' {
            tok.push(c);
        } else {
            flush(&mut tok, &mut out);
            out.push(c);
        }
    }
    flush(&mut tok, &mut out);
    out
}
