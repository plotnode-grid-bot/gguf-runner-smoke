pub fn apply_ledger(start: u64, ledger: &str) -> Option<u64> {
    let mut current = start;
    
    // Helper to trim whitespace (including \r) and skip empty lines
    let lines = ledger.lines().map(|line| {
        let trimmed = line.trim_end_matches(|c| c == '\r' || c == '\n' || c.is_ascii_whitespace());
        if trimmed.is_empty() {
            None
        } else {
            Some(trimmed)
        }
    });
    
    for line_opt in lines {
        match line_opt {
            None => continue, // skip empty lines after trimming
            Some(line) => {
                // Split by whitespace
                let parts: Vec<&str> = line.split_whitespace().collect();
                if parts.len() != 3 {
                    return None; // malformed: not exactly three fields
                }
                
                let base_str = parts[0];
                let word = parts[1];
                let amount_str = parts[2];
                
                if word != "add" {
                    return None; // word must be exactly "add"
                }
                
                // Validate base: no leading zero unless it's exactly "0"
                if base_str.len() > 1 && base_str[0] == '0' {
                    return None; // leading zero not allowed
                }
                if base_str == "0" { /* allowed */ }
                
                // Validate amount: no leading zero unless exactly "0"
                if amount_str.len() > 1 && amount_str[0] == '0' {
                    return None;
                }
                if amount_str == "0" { /* allowed */ }
                
                // Parse base and amount as u64, no sign
                match base_str.parse::<u64>() {
                    Ok(base) => {
                        if base != current {
                            return None; // base must equal current
                        }
                    }
                    Err(_) => return None, // invalid base (non-decimal or overflow during parse)
                }
                
                match amount_str.parse::<u64>() {
                    Ok(amount) => {
                        // Check overflow: current + amount
