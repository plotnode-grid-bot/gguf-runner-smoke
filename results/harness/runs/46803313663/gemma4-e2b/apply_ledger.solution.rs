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

        // Validate base: decimal integer, no sign, no leading zero unless it's "0"
        let base = match base_str.parse::<u64>() {
            Ok(b) => {
                // Check for leading zeros constraint: "No leading zero is allowed. The only zero is the single character 0."
                if base_str.len() > 1 && base_str.starts_with('0') {
                    return None;
                }
                b
            }
            Err(_) => return None,
        };

        // Validate add word: exactly "add", in lowercase
        if add_str != "add" {
            return None;
        }

        // Validate amount: decimal integer, no sign, no leading zero unless it's "0"
        let amount = match amount_str.parse::<u64>() {
            Ok(a) => {
                if amount_str.len() > 1 && amount_str.starts_with('0') {
                    return None;
                }
                a
            }
            Err(_) => return None,
        };

        // Check if the line applies: base equals current
        if base == current {
            // Applying it sets current to current plus the amount. If that addition would overflow a u64, the line does not apply.
            match current.checked_add(amount) {
                Some(new_current) => {
                    current = new_current;
                }
                None => {
                    // Overflow, line does not apply. Since the requirement states: "If any line is malformed or does
