// Nearly right. Breaks only the boundary: a sum of exactly u64::MAX must apply, but this overflow test rejects it.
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
        if base != current || amount >= u64::MAX - current {
            if base == current && amount == 0 {
                continue;
            }
            return None;
        }
        current += amount;
    }
    Some(current)
}
