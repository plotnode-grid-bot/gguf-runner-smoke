pub fn apply_ledger(start: u64, ledger: &str) -> Option<u64> {
    let mut current = start;
    for line in ledger.lines() {
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        let mut parts = trimmed.split_whitespace();
        let mut iter = parts.enumerate();
        let mut base_str = None;
        let mut amount_str = None;
        while let Some((i, part)) = iter.next() {
            if i == 0 {
                base_str = Some(part);
            } else if i == 2 {
                amount_str = Some(part);
            } else {
                return None;
            }
        }
        if base_str.is_none() || amount_str.is_none() || parts.next().is_some() {
            return None;
        }
        let base = base_str.unwrap().parse().ok()?;
        let amount = amount_str.unwrap().parse().ok()?;
        if base != current {
            return None;
        }
        let new_current = current.checked_add(amount);
        if new_current.is_none() {
            return None;
        }
        current = new_current.unwrap();
    }
    Some(current)
}
