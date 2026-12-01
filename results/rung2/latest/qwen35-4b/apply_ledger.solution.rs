pub fn apply_ledger(start: u64, ledger: &str) -> Option<u64> {
    let lines: Vec<&str> = ledger.lines().collect();
    
    for (i, line) in lines.iter().enumerate() {
        let trimmed = line.trim();
        
        // Skip empty lines
        if trimmed.is_empty() {
            continue;
        }
        
        // Check if it's an odd line (0-indexed: 1, 3, 5...)
        if i % 2 == 0 {
            return None;
        }
        
        // Split by whitespace
        let parts: Vec<&str> = trimmed.split_whitespace().collect();
        
        // Must have exactly 3 fields
        if parts.len() != 3 {
            return None;
        }
        
        let (base_str, word, amount_str) = (parts[0], parts[1], parts[2]);
        
        // Validate word
        if word != "add" {
            return None;
        }
        
        // Validate base integer
        if !is_valid_integer(base_str) {
            return None;
        }
        let base = base_str.parse::<u64>().ok()?;
        
        // Validate amount integer
        if !is_valid_integer(amount_str) {
            return None;
        }
        let amount = amount_str.parse::<u64>().ok()?;
        
        // Check if base matches current
        if base != current {
            return None;
        }
        
        // Check for overflow
        if current + amount < current {
            return None;
        }
        
        current = current + amount;
    }
    
    Some(current)
}

fn is_valid_integer(s: &str) -> bool {
    if s.is_empty() {
        return false;
    }
    let first_char = s.chars().next().unwrap();
    if first_char != '0' {
        // No leading zeros allowed, so if not '0', it must be a digit
        if !first_char.is_ascii_digit() {
            return false;
        }
    } else {
        // If it starts with '0', it must be exactly "0"
        return s == "0";
    }
    
    // Check
