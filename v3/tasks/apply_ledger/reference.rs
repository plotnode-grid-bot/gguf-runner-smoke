fn parse_u64(token: &str) -> Option<u64> {
    if token.is_empty() || !token.bytes().all(|byte| byte.is_ascii_digit()) {
        return None;
    }
    if token.len() > 1 && token.starts_with('0') {
        return None;
    }
    token.parse().ok()
}

pub fn apply_ledger(start: u64, text: &str) -> Option<u64> {
    let mut current = start;
    for raw in text.split('\n') {
        let line = raw.trim_matches(|c| c == ' ' || c == '\t' || c == '\r');
        if line.is_empty() {
            continue;
        }
        let mut parts = line.split(|c| c == ' ' || c == '\t').filter(|p| !p.is_empty());
        let base = parse_u64(parts.next()?)?;
        let op = parts.next()?;
        let amount = parse_u64(parts.next()?)?;
        if parts.next().is_some() || op != "add" || base != current {
            return None;
        }
        current = current.checked_add(amount)?;
    }
    Some(current)
}
