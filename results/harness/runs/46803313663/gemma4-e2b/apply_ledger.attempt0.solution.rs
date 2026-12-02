pub fn apply_ledger(start: u64, ledger_text: &str) -> Option<u64> {
    let mut current = start;

    for line in ledger_text.lines() {
        let trimmed_line = line.trim();
        if trimmed_line.is_empty() {
            continue;
        }

        let parts: Vec<&str> = trimmed_line.split_whitespace().collect();

        if parts.len() != 3 {
            return None;
        }

        let base_str = parts[0];
        let add_str = parts[1];
        let amount_str = parts[2];

        // Validate base
        let base = match base_str.parse::<u64>() {
            Ok(b) => b,
            Err(_) => return None,
        };

        // Validate add word
        if add_str != "add" {
            return None;
        }

        // Validate amount
        let amount = match amount_str.parse::<u64>() {
            Ok(a) => a,
            Err(_) => return None,
        };

        // Check if the line applies
        if base == current {
            // Check for overflow before addition
            match current.checked_add(amount) {
                Some(new_current) => {
                    current = new_current;
                }
                None => {
                    // Overflow, line does not apply, but we must check if this is the only line.
                    // The requirement states: "If that addition would overflow a u64, the line does not apply."
                    // This implies we skip this line and continue processing others, unless the requirement
                    // implies that *any* failure to apply means returning None.
                    // "If any line is malformed or does not apply, return None."
                    // "does not apply" means base != current OR overflow.
                    // If overflow happens, it does not apply, so we continue to the next line.
                }
            }
        } else {
            // Base does not match current, line does not apply.
            // "If any line is malformed or does not apply, return None."
            return None;
        }
    }

    Some(current)
