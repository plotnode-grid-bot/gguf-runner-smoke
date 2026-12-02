pub fn apply_ledger(start: u64, text: &str) -> Option<u64> {
    let mut current = start;
    let lines: Vec<&str> = text.lines().collect();

    for line in lines {
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }

        let fields: Vec<&str> = trimmed.split_whitespace().collect();
        if fields.len() != 3 {
            return None;
        }

        let (base_str, word, amount_str) = (fields[0], fields[1], fields[2]);

        if word != "add" {
            return None;
        }

        let base = parse_int(base_str)?;
        let amount = parse_int(amount_str)?;

        if base != current {
            return None;
        }

        if current.checked_add(amount).is_none() {
            return None;
        }

        current = current.checked_add(amount).unwrap();
    }

    Some(current)
}
fn parse_int(s: &str) -> Option<u64> {
    if s.is_empty() {
        return None;
    }
    if s.len() > 1 && s.starts_with('0') {
        return None;
    }
    if !s.chars().all(|c| c.is_ascii_digit()) {
        return None;
    }
    s.parse().ok()
}
