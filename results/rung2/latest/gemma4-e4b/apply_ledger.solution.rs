pub fn apply_ledger(start: u64, ledger: &str) -> Option<u64> {
    let lines: Vec<&str> = ledger.lines().collect();
    let mut current = start;

    for line in lines {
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

        // Helper to validate and parse a non-negative integer without leading zeros (unless it's "0")
        let parse_non_negative_integer = |s: &str| -> Result<u64, &'static str> {
            if s.is_empty() {
                return Err("empty string");
            }
            if s.len() > 1 && s.starts_with('0') {
                return Err("leading zero");
            }
            match s.parse::<u64>() {
                Ok(n) => Ok(n),
                Err(_) => Err("not a valid integer"),
            }
        };

        let base = match parse_non_negative_integer(base_str) {
            Ok(b) => b,
            Err(_) => return None,
        };

        let amount = match parse_non_negative_integer(amount_str) {
            Ok(a) => a,
            Err(_) => return None,
        };

        if base != current {
            return None;
        }

        // Check for overflow before adding
        if let Some(new_current) = current.checked_add(amount) {
            current = new_current;
        } else {
            // Overflow occurred, line does not apply, so the whole ledger is invalid
            return None;
        }
    }

    Some(current)
}
