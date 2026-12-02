// Breaks: hexadecimal digits may be upper or lower case (this accepts lowercase only).
pub fn unescape(s: &str) -> Option<String> {
    let mut out = String::new();
    let mut chars = s.chars();
    while let Some(c) = chars.next() {
        if c != '\\' {
            out.push(c);
            continue;
        }
        match chars.next()? {
            'n' => out.push('\n'),
            't' => out.push('\t'),
            '\\' => out.push('\\'),
            '"' => out.push('"'),
            'x' => {
                let hi = chars.next().filter(|c| !c.is_ascii_uppercase())?.to_digit(16)?;
                let lo = chars.next().filter(|c| !c.is_ascii_uppercase())?.to_digit(16)?;
                let code = hi * 16 + lo;
                if code > 0x7f {
                    return None;
                }
                out.push(char::from_u32(code)?);
            }
            _ => return None,
        }
    }
    Some(out)
}
