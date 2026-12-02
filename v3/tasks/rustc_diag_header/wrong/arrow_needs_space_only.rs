// Breaks: a second line that begins with --> after its spaces is a location line and must be valid. This version treats a line that does not start with spaces and '--> ' as no location.
// A whole number from 1 up, no leading zero, that fits a u32.
fn positive(s: &str) -> Option<u32> {
    let ok = !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit()) && !s.starts_with('0');
    s.parse::<u32>().ok().filter(|_| ok)
}

pub fn rustc_diag_header(text: &str) -> Option<(String, Option<u16>, String, Option<(String, u32, u32)>)> {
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
        if let Some(place) = after.strip_prefix("--> ").filter(|_| after.len() < second.len()) {
            let mut parts = place.rsplitn(3, ':');
            let (col, line, path) = (parts.next()?, parts.next()?, parts.next()?);
            if path.is_empty() || path.contains(' ') || path.contains('\t') {
                return None;
            }
            location = Some((path.to_string(), positive(line)?, positive(col)?));
        }
    }
    Some((level.to_string(), code, message.to_string(), location))
}
