pub fn apply_ledger(start: u64, text: &str) -> Option<u64> {
    let mut current = start;
    for line in text.split('\n') {
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        let fields: Vec<&str> = line.split_whitespace().collect();
        if fields.len() != 3 {
            return None;
        }
        let (base, word, amount) = (&fields[0], &fields[1], &fields[2]);
        let base = parse_uint(base)?;
        let amount = parse_uint(amount)?;
        if word != "add" {
            return None;
        }
        if base != current {
            return None;
        }
        current = current.checked_add(amount)?;
    }
    Some(current)
}
fn parse_uint(s: &str) -> Option<u64> {
    if s.is_empty() {
        return None;
    }
    if s.len() > 1 && s.as_bytes()[0] == b'0' {
        return None;
    }
    let mut value: u64 = 0;
    for c in s.bytes() {
        if c < b'0' || c > b'9' {
            return None;
        }
        let digit = (c - b'0') as u64;
        value = value.checked_mul(10)?.checked_add(digit)?;
    }
    Some(value)
}
