// Breaks: \x needs exactly two hex digits (this accepts one digit when the string ends or a non-digit follows).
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
                let hi = chars.next()?.to_digit(16)?;
                let rest = chars.clone().next();
                let lo = match rest.and_then(|d| d.to_digit(16)) {
                    Some(d) => {
                        chars.next();
                        d
                    }
                    None => {
                        out.push(char::from_u32(hi)?);
                        continue;
                    }
                };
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
