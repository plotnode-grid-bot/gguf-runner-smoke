pub fn apply_ledger(start: u64, text: &str) -> Option<u64> {
    let mut current = start;
    for line in text.split('\n') {
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        let mut fields = line.split_whitespace();
        let base = parse_u64(fields.next()?)?;
        let word = fields.next()?;
        if word != "add" {
            return None;
        }
        let amount = parse_u64(fields.next()?)?;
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

fn parse_u64(s: &str) -> Option<u64> {
    if s.is_empty() {
        return None;
    }
    if s == "0" {
        return Some(0);
    }
    if s.len() > 1 && s.starts_with('0') {
        return None;
    }
    if !s.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    s.parse::<u64>().ok()
}
