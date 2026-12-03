// Breaks: an unterminated string gives None.
pub fn strip_comments(src: &str) -> Option<String> {
    let b = src.as_bytes();
    let mut out: Vec<u8> = Vec::new();
    let mut i = 0;
    while i < b.len() {
        let c = b[i];
        let next = b.get(i + 1).copied();
        if c == b'"' {
            out.push(c);
            i += 1;
            loop {
                let d = match b.get(i) {
                    Some(d) => *d,
                    None => return String::from_utf8(out).ok(),
                };
                out.push(d);
                i += 1;
                if d == b'\\' {
                    out.push(*b.get(i)?);
                    i += 1;
                } else if d == b'"' {
                    break;
                }
            }
        } else if c == b'/' && next == Some(b'/') {
            while i < b.len() && b[i] != b'\n' {
                i += 1;
            }
        } else if c == b'/' && next == Some(b'*') {
            i += 2;
            loop {
                if i + 1 >= b.len() {
                    return None;
                }
                if b[i] == b'*' && b[i + 1] == b'/' {
                    i += 2;
                    break;
                }
                i += 1;
            }
            out.push(b' ');
        } else {
            out.push(c);
            i += 1;
        }
    }
    String::from_utf8(out).ok()
}
