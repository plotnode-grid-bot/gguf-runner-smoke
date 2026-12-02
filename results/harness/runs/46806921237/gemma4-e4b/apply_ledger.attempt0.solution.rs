fn is_valid_u64(s: &str) -> Option<u64> {
    if s.is_empty() {
        return None;
    }
    if s.starts_with('0') && s.len() > 1 {
        return None; // Leading zero not allowed unless it's just "0"
    }
    if s.contains(|c: char| !c.is_ascii_digit()) {
        return None;
    }
    s.parse::<u64>().ok()
}
pub fn apply_ledger(start: u64, text: &str) -> Option<u64> {
    let lines: Vec<&str> = text.lines().collect();
    let mut current = start;

    for line in lines {
        let trimmed_line = line.trim();
        if trimmed_line.is_empty() {
            continue;
        }

        let parts: Vec<&str> = trimmed_line.split_whitespace().collect();

        if parts.len() != 3 {
            return None; // Malformed: wrong number of fields
        }

        let base_str = parts[0];
        let word = parts[1];
        let amount_str = parts[2];

        // Validate base
        let base = match is_valid_u64(base_str) {
            Some(b) => b,
            None => return None,
        };

        // Validate word
        if word != "add" {
            return None; // Malformed: wrong word
        }

        // Validate amount
        let amount = match is_valid_u64(amount_str) {
            Some(a) => a,
            None => return None,
        };

        // Check if the line applies
        if base != current {
            return None; // Does not apply
        }

        // Check for overflow before adding
        match current.checked_add(amount) {
            Some(new_current) => {
                current = new_current;
            }
            None => {
                return None; // Overflow
            }
        }
    }

    Some(current)
}
