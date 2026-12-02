pub fn apply_ledger(start: u64, text: &str) -> Option<u64> {
    let mut current = start;
    for line in text.split('\n') {
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        let mut fields = line.split_whitespace();
        let base = fields.next()?.parse::<u64>()?;
        let word = fields.next()?;
        let amount = fields.next()?;
        if word != "add" {
            return None;
        }
        if fields.next().is_some() {
            return None;
        }
        if base != current {
            return None;
        }
        let amount = amount.parse::<u64>()?;
        current = current.checked_add(amount)?;
    }
    Some(current)
}

fn parse_u64(s: &str) -> Option<u64> {
    if s.is_empty() {
        return None;
    }
    if s.len() > 1 && s.starts_with('0') {
        return None;
    }
    s.parse::<u64>().ok()
}
