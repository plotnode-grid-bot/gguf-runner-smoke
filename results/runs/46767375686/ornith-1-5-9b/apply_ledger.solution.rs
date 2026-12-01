pub fn apply_ledger(start: u64, text: &str) -> Option<u64> {
    let mut current = start;
    for line in text.split('\n') {
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        let mut fields = line.split_whitespace();
        let base = fields.next()?.parse::<u64>()?;
        if fields.next()? != "add" {
            return None;
        }
        let amount = fields.next()?.parse::<u64>()?;
        if fields.next().is_some() {
            return None;
        }
        if base != current {
            return None;
        }
        current = current.checked_add(amount)?;
    }
    Some(current)
}
