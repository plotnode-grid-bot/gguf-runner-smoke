pub fn tokenize(src: &str) -> Result<Vec<String>, usize> {
    let b = src.as_bytes();
    let mut out = Vec::new();
    let mut i = 0;
    while i < b.len() {
        let c = b[i];
        let start = i;
        if c == b' ' {
            i += 1;
        } else if c.is_ascii_digit() {
            while i < b.len() && b[i].is_ascii_digit() {
                i += 1;
            }
            let digits = &src[start..i];
            let glued = i < b.len() && (b[i].is_ascii_alphabetic() || b[i] == b'_');
            let leading_zero = digits.len() > 1 && digits.starts_with('0');
            if glued || leading_zero || digits.len() > 5 || digits.parse::<u32>().unwrap() > 65535 {
                return Err(start);
            }
            out.push(format!("num:{digits}"));
        } else if c.is_ascii_alphabetic() || c == b'_' {
            while i < b.len() && (b[i].is_ascii_alphanumeric() || b[i] == b'_') {
                i += 1;
            }
            let word = &src[start..i];
            let kind = if matches!(word, "let" | "fn" | "return") { "key" } else { "name" };
            out.push(format!("{kind}:{word}"));
        } else {
            let two = src.get(i..i + 2).unwrap_or("");
            if ["==", "!=", "<=", ">=", "->"].contains(&two) {
                out.push(format!("op:{two}"));
                i += 2;
            } else if b"+-*/<>=(){};,".contains(&c) {
                out.push(format!("op:{}", c as char));
                i += 1;
            } else {
                return Err(start);
            }
        }
    }
    Ok(out)
}
