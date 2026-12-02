// Breaks: a multi-byte character after \x must give None, not a panic (this slices bytes).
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
                let rest = chars.as_str();
                let code = u32::from_str_radix(&rest[..2], 16).ok()?;
                chars.next();
                chars.next();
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
