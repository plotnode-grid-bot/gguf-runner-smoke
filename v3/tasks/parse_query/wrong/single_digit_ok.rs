// Breaks: nearly right: %X with a bad or missing second hex digit is an error (this reads it as 0).
fn hex(b: u8) -> Option<u8> {
    (b as char).to_digit(16).map(|d| d as u8)
}

fn decode(t: &str) -> Option<String> {
    let b = t.as_bytes();
    let mut out = Vec::new();
    let mut i = 0;
    while i < b.len() {
        match b[i] {
            b'+' => {
                out.push(b' ');
                i += 1;
            }
            b'%' => {
                let hi = hex(*b.get(i + 1)?)?;
                let lo = b.get(i + 2).and_then(|c| hex(*c));
                out.push(hi * 16 + lo.unwrap_or(0));
                i += 3;
            }
            c => {
                out.push(c);
                i += 1;
            }
        }
    }
    String::from_utf8(out).ok()
}

pub fn parse_query(s: &str) -> Option<Vec<(String, String)>> {
    if s.is_empty() {
        return Some(Vec::new());
    }
    let mut out = Vec::new();
    for seg in s.split('&') {
        let (k, v) = seg.split_once('=').unwrap_or((seg, ""));
        if k.is_empty() {
            return None;
        }
        out.push((decode(k)?, decode(v)?));
    }
    Some(out)
}
