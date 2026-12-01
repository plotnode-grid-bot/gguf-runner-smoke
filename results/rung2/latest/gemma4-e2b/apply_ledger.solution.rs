pub fn apply_ledger(start: u64, ledger_text: &str) -> Option<u64> {
    let mut current = start;

    for line in ledger_text.lines() {
        let trimmed_line = line.trim();
        if trimmed_line.is_empty() {
            continue;
        }

        let parts: Vec<&str> = trimmed_line.split_whitespace().collect();

        if parts.len() == 3 {
            let base_str = parts[0];
            let add_word = parts[1];
            let amount_str = parts[2];

            // Check if the word is exactly "add" in lowercase
            if add_word != "add" {
                return None;
            }

            // Parse base
            let base = match base_str.parse::<u64>() {
                Ok(b) => b,
                Err(_) => return None,
            };

            // Parse amount
            let amount = match amount_str.parse::<u64>() {
                Ok(a) => a,
                Err(_) => return None,
            };

            // Check for leading zeros or invalid zero representation for base and amount
            // Since we are parsing directly to u64, standard parsing handles most invalid formats
            // like "01" or "00" if they are not valid u64 representations, but we need to be careful
            // about the "No leading zero is allowed. The only zero is the single character 0." rule.
            // If base_str is "0", it parses to 0, which is allowed.
            // If base_str is "01", parse::<u64>() will succeed (1), which violates the rule.
            // We must check the string representation against the rules.

            if base_str.len() > 1 && base_str.starts_with('0') {
                return None; // Leading zero check
            }
            if base_str != "0" && base_str.starts_with('0') {
                // This case is covered by the above, but explicitly checking for non-"0" starting with '0'
                // ensures strict adherence.
                return None;
            }

            if amount_
