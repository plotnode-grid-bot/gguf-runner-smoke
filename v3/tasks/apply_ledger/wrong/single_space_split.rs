// Breaks: fields are separated by one or more spaces or tabs. This version splits on single spaces only.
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
        let parts: Vec<&str> = line.split(' ').collect();
        if parts.len() != 3 || parts[1] != "add" {
            return None;
        }
        let (base, amount) = (num(parts[0])?, num(parts[2])?);
        if base != current {
            return None;
        }
        current = current.checked_add(amount)?;
    }
    Some(current)
}
