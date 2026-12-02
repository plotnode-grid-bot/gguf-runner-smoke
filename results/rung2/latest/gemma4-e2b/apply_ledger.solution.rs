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
        let add_word = parts[1];
        let amount_str = parts[2];

        // Check if the word is exactly "add" in lowercase
        if add_word != "add" {
            return None;
        }

        // Parse base
        let base: u64 = match base_str.parse() {
            Ok(b) => b,
            Err(_) => return None,
        };

        // Parse amount
        let amount: u64 = match amount_str.parse() {
            Ok(a) => a,
            Err(_) => return None,
        };

        // Check for leading zeros or invalid zero representation for base and amount
        // Since we are parsing directly to u64, standard parsing handles most invalid formats
        // like "01" or "00" if they are not valid u64 representations, but we need to be strict
        // about the requirement: "No leading zero is allowed. The only zero is the single character 0."
        if base_str.len() > 1 && base_str.starts_with('0') {
            return None;
        }
        if amount_str.len() > 1 && amount_str.starts_with('0') {
            return None;
        }
        if base_str == "0" && base_str.len() > 1 { // Should be caught above, but for clarity
             return None;
        }
        if amount_str == "0" && amount_str.len() > 1 { // Should be caught above
             return None;
        }


        // Check if the line applies
        if base == current {
            // Check for overflow before addition
