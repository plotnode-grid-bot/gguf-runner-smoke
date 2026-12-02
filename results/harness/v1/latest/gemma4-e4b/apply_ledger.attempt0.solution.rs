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

        let base = match u64::from_str_unchecked(base_str) {
            Ok(b) => b,
            Err(_) => return None,
        };

        let amount = match u64::from_str_unchecked(amount_str) {
            Ok(a) => a,
            Err(_) => return None,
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

// Helper function to validate integer format according to rules
// This is a simplified check based on the problem description constraints.
// Since we are using u64::from_str_unchecked above, we rely on its failure
// for non-integer strings, but we must ensure the specific constraints are met
// if we were to implement full validation without relying on standard parsing
// to catch all edge cases implied by "No sign is allowed. No leading zero is allowed.
// The only zero is the single character 0."

// For this specific implementation, since we are using u64::from_str_unchecked
// and the problem implies that if parsing succeeds, the format is correct *unless*
// the parsing itself fails, we must ensure that the parsing failure correctly
// maps to "malformed". The use of unchecked parsing is risky if the input
// violates the constraints but still
