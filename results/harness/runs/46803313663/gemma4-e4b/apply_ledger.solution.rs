pub fn apply_ledger(start: u64, ledger: &str) -> Option<u64> {
    let mut current = start;

    for line in ledger.lines() {
        let trimmed_line = line.trim();
        if trimmed_line.is_empty() {
            continue;
        }

        let parts: Vec<&str> = trimmed_line.split_whitespace().collect();

        if parts.len() != 3 {
            return None;
        }

        let base_str = parts[0];
        let word = parts[1];
        let amount_str = parts[2];

        if word != "add" {
            return None;
        }

        let base = match parse_u64_strict(base_str) {
            Some(b) => b,
            None => return None,
        };

        let amount = match parse_u64_strict(amount_str) {
            Some(a) => a,
            None => return None,
        };

        if base != current {
            return None;
        }

        match current.checked_add(amount) {
            Some(new_current) => current = new_current,
            None => return None, // Overflow
        }
    }

    Some(current)
}

/// Parses a string into a u64, strictly enforcing the rules:
/// 1. Must be a decimal integer.
/// 2. No sign allowed.
/// 3. No leading zero allowed, unless the number is exactly "0".
fn parse_u64_strict(s: &str) -> Option<u64> {
    if s.is_empty() {
        return None;
    }

    // Check for signs (Rule 2)
    if s.starts_with('-') || s.starts_with('+') {
        return None;
    }

    // Check for leading zeros (Rule 3)
    if s.len() > 1 && s.starts_with('0') {
        return None;
    }

    match u64::from_str(s) {
        Ok(val) => Some(val),
        Err(_) => None, // Catches
