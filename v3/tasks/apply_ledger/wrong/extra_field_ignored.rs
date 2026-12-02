// Breaks: any extra field makes the line malformed. This version reads the first three fields and ignores the rest.
fn num(t: &str) -> Option<u64> {
    if t.is_empty() || !t.bytes().all(|b| b.is_ascii_digit()) || (t.len() > 1 && t.starts_with('0')) {
        return None;
    }
    t.parse().ok()
}

pub fn apply_ledger(start: u64, text: &str) -> Option<u64> {
    let mut current = start;
    for line in text.lines() {
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        let mut parts = line.split_whitespace();
        let base = num(parts.next()?)?;
        if parts.next()? != "add" {
            return None;
        }
        let amount = num(parts.next()?)?;
        if base != current {
            return None;
        }
        current = current.checked_add(amount)?;
    }
    Some(current)
}
