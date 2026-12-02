// Breaks: no leading zero is allowed. Digits are checked, but 007 is read as 7.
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
        let digits = |s: &str| !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit());
        if !digits(parts[0]) || !digits(parts[2]) {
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
