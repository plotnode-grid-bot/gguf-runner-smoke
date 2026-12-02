pub fn apply_ledger(start: u64, text: &str) -> Option<u64> {
    let mut current = start;
    for line in text.lines() {
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        let mut parts = trimmed.split_whitespace();
        let mut iter = parts.take(3);
        let base = iter.next()?;
        let action = iter.next()?;
        let amount = iter.next()?;
        if base != "0" || action != "add" || amount.chars().any(|c| !c.is_numeric()) {
            return None;
        }
        let amount: u64 = amount.parse().unwrap();
        if u64::MAX - current < amount {
            return None;
        }
        current += amount;
    }
    Some(current)
}
