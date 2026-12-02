// Breaks: no sign is allowed. It relies on str::parse, which accepts a leading plus sign (seen in a stored model answer).
pub fn apply_ledger(start: u64, ledger: &str) -> Option<u64> {
    let mut current = start;
    for line in ledger.lines() {
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        let parts: Vec<&str> = line.split_whitespace().collect();
        if parts.len() != 3 || parts[1] != "add" {
            return None;
        }
        if (parts[0].len() > 1 && parts[0].starts_with('0')) || (parts[2].len() > 1 && parts[2].starts_with('0')) {
            return None;
        }
        let base: u64 = parts[0].parse().ok()?;
        let amount: u64 = parts[2].parse().ok()?;
        if base != current {
            return None;
        }
        current = current.checked_add(amount)?;
    }
    Some(current)
}
