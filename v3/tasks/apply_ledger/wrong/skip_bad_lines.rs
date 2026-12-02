// Breaks: a line that does not apply fails the whole ledger. This version skips stale or overflowing lines and goes on.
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
        let parts: Vec<&str> = line.split_whitespace().collect();
        if parts.len() != 3 || parts[1] != "add" {
            return None;
        }
        let (base, amount) = (num(parts[0])?, num(parts[2])?);
        if base != current {
            continue;
        }
        if let Some(next) = current.checked_add(amount) {
            current = next;
        }
    }
    Some(current)
}
