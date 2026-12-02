pub fn apply_ledger(start: u64, ledger: &str) -> Option<u64> {
    let mut current = start;
    let mut lines = ledger.lines();

    while let Some(line) = lines.next() {
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }

        let fields: Vec<&str> = trimmed.split_whitespace().collect();
        if fields.len() != 3 {
            return None;
        }

        let base_str = fields[0];
        let action_str = fields[1];
        let amount_str = fields[2];

        if action_str != "add" {
            return None;
        }

        let base = parse_u64(base_str)?;
        let amount = parse_u64(amount_str)?;

        if base != current {
            return None;
        }

        let new_current = current.checked_add(amount)?;
        current = new_current;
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
    if s == "0" {
        return Some(0);
    }
    if !s.chars().all(|c| c.is_ascii_digit()) {
        return None;
    }
    s.parse::<u64>().ok()
}
