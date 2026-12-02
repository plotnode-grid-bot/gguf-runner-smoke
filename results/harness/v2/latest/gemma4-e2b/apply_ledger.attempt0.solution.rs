fn parse_amount(s: &str) -> Option<u64> {
    if s.is_empty() {
        return None;
    }
    if s.len() > 1 && s.starts_with('0') {
        return None;
    }
    if s.contains(|c: char| !c.is_ascii_digit()) {
        return None;
    }
    if let Ok(num) = s.parse::<u64>() {
        return Some(num);
    }
    None
}

fn apply_ledger_line(current: u64, line: &str) -> Option<u64> {
    let parts: Vec<&str> = line.split_whitespace().collect();

    if parts.len() != 3 {
        return None;
    }

    let base_str = parts[0];
    let add_word = parts[1];
    let amount_str = parts[2];

    if add_word != "add" {
        return None;
    }

    let base = match parse_amount(base_str) {
        Some(b) => b,
        None => return None,
    };

    let amount = match parse_amount(amount_str) {
        Some(a) => a,
        None => return None,
    };

    if base == current {
        let new_current = match current.checked_add(amount) {
            Some(c) => c,
            None => return None, // Overflow
        };
        return Some(new_current);
    }

    None
}

fn apply_ledger(start: u64, text: &str) -> Option<u64> {
    let mut current = start;

    for line in text.lines() {
        let trimmed_line = line.trim();

        if trimmed_line.is_empty() {
            continue;
        }

        // Check if the line matches the expected format: base add amount
        let parts: Vec<&str> = trimmed_line.split_whitespace().collect();

        if parts.len() == 3 {
            let base_str = parts[0];
            let add_word =
