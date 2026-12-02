// Breaks: a number with more than one digit may not start with 0. This version accepts 007.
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
            let d = &src[start..i];
            let value = d.trim_start_matches('0');
            if (i < b.len() && (b[i].is_ascii_alphabetic() || b[i] == b'_')) || value.len() > 5 || value.parse::<u32>().unwrap_or(0) > 65535 {
                return Err(start);
            }
            out.push(format!("num:{d}"));
        } else if c.is_ascii_alphabetic() || c == b'_' {
            while i < b.len() && (b[i].is_ascii_alphanumeric() || b[i] == b'_') {
                i += 1;
            }
            let w = &src[start..i];
            out.push(if matches!(w, "let" | "fn" | "return") { format!("key:{w}") } else { format!("name:{w}") });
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
