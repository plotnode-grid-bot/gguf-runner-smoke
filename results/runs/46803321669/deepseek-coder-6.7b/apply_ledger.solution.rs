fn apply_ledger(start: u64, ledger: &str) -> Option<u64> {
    let mut current = start;
    for line in ledger.lines() {
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        let mut parts = trimmed.split_whitespace();
        let mut iter = parts.into_iter();
        let base = match iter.next()?.parse::<u64>() {
            Ok(n) => n,
            Err(_) => return None,
        };
        if base != current {
            return None;
        }
        let add = iter.next()?;
        if add != "add" {
            return None;
        }
        let amount = match iter.next()?.parse::<u64>() {
            Ok(n) => n,
            Err(_) => return None,
        };
        if current.checked_add(amount).is_none() {
            return None;
        }
        current = current.checked_add(amount)?;
    }
    Some(current)
}
