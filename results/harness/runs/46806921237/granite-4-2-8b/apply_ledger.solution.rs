fn apply_ledger(start: u64, text: &str) -> Option<u64> {
    let mut current = start;
    
    // Helper to parse a decimal integer string without leading zeros (except "0")
    fn parse_amount(s: &str) -> Option<u64> {
        if s.is_empty() {
            return None;
        }
        if s == "0" {
            return Some(0);
        }
        if s.starts_with('0') && s.len() > 1 {
            return None; // leading zero not allowed
        }
        if !s.bytes().all(|b| b >= b'0' && b <= b'9') {
            return None;
        }
        match u64::from_str_radix(s, 10) {
            Ok(v) => Some(v),
            Err(_) => None,
        }
    }
    
    // Split by newline
    let lines: Vec<&str> = text.split('\n').map(|s| s.trim()).collect();
    
    for line in lines {
        if line.is_empty() {
            continue;
        }
        let parts: Vec<&str> = line.split_whitespace().collect();
        if parts.len() != 3 {
            return None;
        }
        let base_str = parts[0];
        let mid = parts[1];
        let amount_str = parts[2];
        
        if mid != "add" {
            return None;
        }
        
        // Parse base
        match parse_amount(base_str) {
            None => return None,
            Some(base) => {
                if base != current {
                    return None;
                }
            }
        }
        
        // Parse amount
        match parse_amount(amount_str) {
            None => return None,
            Some(amount) => {
                // Check overflow before adding
                if amount == 0 {
                    // No change, still applies
                } else if current > u64::MAX - amount {
                    return None; // would overflow
                } else {
                    current = current + amount;
                }
            }
        }
