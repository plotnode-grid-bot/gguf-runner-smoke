// Breaks: length is counted in characters, not bytes.
fn flush(tok: &mut Vec<char>, out: &mut String) {
    let n = tok.iter().map(|c| c.len_utf8()).sum::<usize>();
    let plain_word = tok.iter().all(|c| c.is_alphabetic()) && n < 12;
    if n >= 8 && !plain_word {
        let k = tok.len().saturating_sub(4);
        out.extend(std::iter::repeat('*').take(k));
        out.extend(&tok[k..]);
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
