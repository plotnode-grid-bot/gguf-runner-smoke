// Breaks: a broken location line makes the whole result None. This version keeps the header and returns location None.
// A whole number of at least `min`, no leading zero, that fits a u32.
fn number(s: &str, min: u32) -> Option<u32> {
    let ok = !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit()) && !(s.len() > 1 && s.starts_with('0'));
    s.parse::<u32>().ok().filter(|&v| ok && v >= min)
}

pub fn rustc_diag_header(text: &str) -> Option<(String, Option<u16>, String, Option<(String, u32, Option<u32>)>)> {
    let mut lines = text.split('\n');
    let header = lines.next()?;
    let level = ["error", "warning", "note", "help"].into_iter().find(|l| header.starts_with(l))?;
    let mut rest = &header[level.len()..];
    let mut code = None;
    if let (Some(c), "error") = (rest.strip_prefix("[E"), level) {
        let digits = c.get(..4).filter(|d| d.bytes().all(|b| b.is_ascii_digit()))?;
        code = Some(digits.parse::<u16>().ok()?);
        rest = c[4..].strip_prefix(']')?;
    }
    let message = rest.strip_prefix(": ")?;
    let blank = |c: char| c == ' ' || c == '\t' || c == '\r';
    if message.is_empty() || message.starts_with(blank) || message.ends_with(blank) {
        return None;
    }
    let mut location = None;
    if let Some(second) = lines.next() {
        let after = second.trim_start_matches(' ');
        if after.starts_with("-->") {
            let place = after.strip_prefix("--> ").filter(|_| after.len() < second.len())?;
            let Some((head, last)) = place.rsplit_once(':') else { return Some((level.to_string(), code, message.to_string(), None)) };
            let (path, line, col) = match head.rsplit_once(':') {
                Some((p, l)) if !l.is_empty() && l.bytes().all(|b| b.is_ascii_digit()) => (p, number(l, 1).unwrap_or(1), number(last, 0)),
                _ => (head, number(last, 1).unwrap_or(1), None),
            };
            if path.is_empty() || path.contains(' ') || path.contains('\t') {
                return None;
            }
            location = Some((path.to_string(), line, col));
        }
    }
    Some((level.to_string(), code, message.to_string(), location))
}
