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
        // Check all chars are digits
        if !s.bytes().all(|b| b >= b'0' && b <= b'9') {
            return None;
        }
        // Try to parse; if overflow happens during parsing, we need to detect it.
        // Since we only accept valid decimal without leading zeros and no sign,
        // we can parse with u64::from_str_radix safely? But from_str_radix may return None on overflow? No, it returns None on invalid, not overflow.
        // So we need to parse manually or use from_str_radix and then check if the parsed value is <= max? Actually from_str_radix returns Ok(value) even if value > u64::MAX? No, it returns Ok(value) only if value fits in u64. In Rust, from_str_radix for base 10 will return Ok(value) only if value <= u64::MAX. So it's safe.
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
        // Parse line
        let parts: Vec<&str> = line.split_whitespace().collect();
        if parts.len() != 3 {
            return None;
        }
        let base_str = parts[0];
